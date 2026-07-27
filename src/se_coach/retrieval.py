"""The retrieval seam (JAM-62).

The single place the system calls the Knowledge Base. One retrieve, one chunk
shape, shared by the two callers that need it:

  - the engine, which needs the chunk TEXT to build context for the model, plus
    the uri for citation;
  - the ingestion-boundary eval (evals/boundary.py), which needs only the uri,
    to prove every retrieved chunk came from kb/.

Shared rather than duplicated on purpose. If the eval retrieved by its own copy
of this call, it would be certifying a path the engine does not actually use;
the boundary guarantee only means something if the eval exercises the same
retrieve the engine does. So the eval imports RetrievedChunk and retrieve from
here and narrows to the fields it reads. Dependency points the right way: the
eval builds on the engine, not the reverse.

The uri and score parsing below is proven: the boundary job has run this shape
against the live KB and passed. The text field is the one addition the eval
never exercised, so it is the field to watch on the engine's first live call.
"""

from dataclasses import dataclass, field

# The live context width, shared for the same reason retrieve() is: the worker
# binds it into the engine's retriever, and the answer-quality eval binds it
# into its own, so a measurement of answer quality is a measurement of what
# production actually ships. It was a literal in both places, which is how an
# eval quietly starts grading a context size the worker no longer uses (JAM-295).
#
# `k` stays a REQUIRED parameter on retrieve() rather than defaulting to this.
# The ingestion-boundary eval deliberately retrieves wider — k=10, for a larger
# provenance sample — and a default would let that difference disappear into an
# omitted argument instead of being stated at the call site.
RETRIEVAL_K = 6


@dataclass(frozen=True)
class RetrievedChunk:
    """One retrieve() result, whole.

    uri and score are what the boundary eval reads; text and metadata are what
    the engine adds. text and metadata default, so a caller that cares only about
    provenance (the eval) can construct a chunk without pretending to have
    content it never looked at. content/schema.md keeps the metadata contract;
    here it is an opaque dict passed through for the prompt builder to use.
    """

    uri: str
    score: float
    text: str = ""
    metadata: dict = field(default_factory=dict)


def retrieve(kb_id: str, query: str, region: str, k: int) -> list[RetrievedChunk]:
    """One KB retrieve(), flattened to the full chunk shape.

    retrieve, not retrieve_and_generate: the engine does its own generation with
    its own prompt and schema, so asking Bedrock to synthesise an answer here
    would both duplicate that and take the control of context assembly away from
    the engine. The KB's job is to hand back passages; the model call is the
    engine's.
    """
    import boto3

    client = boto3.client("bedrock-agent-runtime", region_name=region)
    resp = client.retrieve(
        knowledgeBaseId=kb_id,
        retrievalQuery={"text": query},
        retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": k}},
    )

    chunks: list[RetrievedChunk] = []
    for result in resp.get("retrievalResults", []):
        uri = result.get("location", {}).get("s3Location", {}).get("uri", "")
        text = result.get("content", {}).get("text", "")
        chunks.append(
            RetrievedChunk(
                uri=uri,
                score=result.get("score", 0.0),
                text=text,
                metadata=result.get("metadata", {}),
            )
        )
    return chunks
