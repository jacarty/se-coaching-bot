"""Ingestion-boundary eval."""

import sys
from dataclasses import dataclass

# Prefixes are matched against the S3 object key (the part after the bucket).
# kb/ is the only permitted source; the other two are the segregated subtrees
# that must never reach the retrieval corpus. See content/schema.md section 5.
ALLOWED_PREFIX = "kb/"
FORBIDDEN_PREFIXES = ("eval/", "fixtures/")


@dataclass(frozen=True)
class RetrievedChunk:
    """The provenance-bearing slice of one retrieve() result.

    uri is the S3 location Bedrock returns for the chunk's source object, e.g.
    s3://se-coach-kb-corpus/kb/vendor/corvus-overview.md. score is the retrieval
    distance, carried only so the report can show how confidently a forbidden
    chunk was matched, on the day one ever is.
    """

    uri: str
    score: float


@dataclass(frozen=True)
class BoundaryReport:
    """The verdict for one query. holds is the only thing callers must read."""

    query: str
    total: int
    offending: tuple[RetrievedChunk, ...]

    @property
    def holds(self) -> bool:
        return not self.offending


def object_key(uri: str) -> str:
    """Return the object key from an s3://bucket/key URI.

    s3://se-coach-kb-corpus/kb/vendor/x.md -> kb/vendor/x.md. A URI that is not
    an s3:// URI is returned unchanged, so it fails the prefix test rather than
    parsing to something spuriously allowed.
    """
    if not uri.startswith("s3://"):
        return uri
    _, _, remainder = uri[len("s3://") :].partition("/")
    return remainder


def is_allowed(uri: str) -> bool:
    """True iff the chunk's source key sits under the one permitted prefix.

    The check is positive, not a blocklist: the key must start with kb/. A file
    dropped at the bucket root, or under some third prefix nobody thought to
    forbid, fails this without needing to be enumerated. FORBIDDEN_PREFIXES
    exists only to make the report legible, not to make the decision.
    """
    return object_key(uri).startswith(ALLOWED_PREFIX)


def classify_results(query: str, chunks: list[RetrievedChunk]) -> BoundaryReport:
    """Pure core: partition one query's chunks into allowed and offending.

    No network, no SDK, no filesystem. Everything above this line can be
    exercised with fabricated chunks, including the cases that must never occur
    against the real KB: an eval/ chunk, a fixtures/ chunk, a bucket-root object.
    """
    offending = tuple(c for c in chunks if not is_allowed(c.uri))
    return BoundaryReport(query=query, total=len(chunks), offending=offending)


# --- AWS layer ---------------------------------------------------------------
# Everything below needs credentials and a live KB. Kept out of the pure core so
# the core stays testable offline.


def _ssm_parameter(name: str, region: str) -> str:
    import boto3

    ssm = boto3.client("ssm", region_name=region)
    return ssm.get_parameter(Name=name)["Parameter"]["Value"]


def _retrieve(kb_id: str, query: str, region: str, k: int) -> list[RetrievedChunk]:
    """One retrieve() call, flattened to the provenance we care about.

    Uses retrieve (not retrieve_and_generate): the boundary is a property of what
    the KB will hand back, and invoking a model to synthesise an answer would
    only add cost and a second failure mode to a question about retrieval.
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
        chunks.append(RetrievedChunk(uri=uri, score=result.get("score", 0.0)))
    return chunks


def _transcript_queries() -> list[str]:
    """Query strings drawn from the eval transcripts, one per file.

    Deliberately the eval corpus, not the kb corpus: these are the strings that
    would light up eval/ chunks if the boundary were broken. The filename stem,
    minus its tNN- prefix, gives a customer-and-scenario phrase distinctive
    enough to be a meaningful probe (e.g. "meridian missing metrics") without
    reading the files at runtime.
    """
    from evals.validators import transcripts_dir

    queries = []
    for path in sorted(transcripts_dir().glob("t*.md")):
        stem = path.stem.split("-", 1)[1] if "-" in path.stem else path.stem
        queries.append(stem.replace("-", " "))
    return queries


# A query that must return kb/ content. Phrased to sit squarely in the corpus
# (MEDDPICC qualification guidance is the spine of kb/meddpicc/), so an empty
# result means the retrieval path is dead, not that the query missed.
POSITIVE_CONTROL = "MEDDPICC qualification coaching guidance"


def run(region: str = "eu-west-1", k: int = 10) -> int:
    kb_id = _ssm_parameter("/se-coach/kb-id", region)

    # Positive control first. If retrieval is dead, everything else passes
    # vacuously, so there is no point reporting boundary results we cannot trust.
    control = _retrieve(kb_id, POSITIVE_CONTROL, region, k)
    if not control:
        print(f"FAIL positive control: {POSITIVE_CONTROL!r} returned no chunks.")
        print("Retrieval path is not answering; boundary results would be vacuous.")
        return 1
    if control_report := classify_results(POSITIVE_CONTROL, control).offending:
        # The control query itself pulled a forbidden chunk. Strong signal.
        for c in control_report:
            print(f"FAIL positive control: forbidden source {c.uri!r} (score {c.score:.3f})")
        return 1
    print(f"positive control: {len(control)} chunks, all from {ALLOWED_PREFIX} (retrieval live).\n")

    reports = [classify_results(q, _retrieve(kb_id, q, region, k)) for q in _transcript_queries()]

    breached = [r for r in reports if not r.holds]
    for r in breached:
        for c in r.offending:
            print(f"FAIL {r.query!r}: forbidden source {c.uri!r} (score {c.score:.3f})")

    checked = sum(r.total for r in reports)
    print(
        f"\n{len(reports) - len(breached)}/{len(reports)} queries clean "
        f"across {checked} retrieved chunks."
    )
    return 1 if breached else 0


def main() -> int:
    return run()


if __name__ == "__main__":
    sys.exit(main())
