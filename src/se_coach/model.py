"""The model seam (JAM-62).

The single point where the engine calls a language model. Design B: the seam is
a uniform text pipe. Every model, whatever its family, is invoked the same way
and returns raw text.

  generate(prompt: str) -> str

Parsing that text into a MeddpiccQualification happens one layer up, in the
engine, by a single path that judges every model identically. That uniformity is
the point. This project sets out to eval different models against the same task,
and a seam that guaranteed structure by grammar-level constraint for Claude but
by prompt-and-parse for others would compare Claude-under-constraint against
Titan-under-pressure: not like with like. One parse, one leveller, so
schema-conformance becomes an observable per model rather than something the seam
papers over differently for each.

Claude on Bedrock does support grammar-level structured output
(outputConfig.textFormat), and the FCA bot used it to good effect. It is not
discarded here; it is demoted to an optional enhancement behind enforce_schema,
defaulting OFF. Production may switch it on for reliability; the model eval
leaves it off so that every model's raw ability to hit the contract is what gets
measured. Building the base text path first and this flag second keeps the seam
honest: the loop closes without the enhancement, and the enhancement never
becomes load-bearing.

Model selection is not made here. The inference model id comes from SSM
(/se-coach/inference-model-id, written by Terraform) and is injected by the
caller, so evaluating a different model is a construction-time choice, not a code
change.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ModelClient(Protocol):
    """What the engine needs from a model: text in, text out, plus its identity.

    A Protocol, so the fake and the Bedrock implementation relate by shape alone;
    a test never imports boto3. model_id is on the interface because the model
    eval must know which model produced a given result, and the engine stamps it
    from here rather than guessing.
    """

    @property
    def model_id(self) -> str: ...

    def generate(self, prompt: str) -> str: ...


class BedrockModelClient:
    """The real seam: one Converse call, its text flattened out.

    Converse (not invoke_model) because it is uniform across model families, so
    swapping the injected model_id for an eval does not change this code. That
    uniformity is precisely what Design B needs from the transport.
    """

    def __init__(
        self,
        model_id: str,
        region: str = "eu-west-1",
        *,
        enforce_schema: bool = False,
        schema_json: str | None = None,
    ) -> None:
        # enforce_schema OFF by default: the eval path wants raw capability, and
        # a default-on constraint would silently make Claude's numbers
        # incomparable to models that cannot honour it. Production opts in.
        if enforce_schema and schema_json is None:
            raise ValueError("enforce_schema=True requires schema_json")
        self._model_id = model_id
        self._region = region
        self._enforce_schema = enforce_schema
        self._schema_json = schema_json
        self._client = None  # lazily constructed; see _bedrock()

    @property
    def model_id(self) -> str:
        return self._model_id

    def _bedrock(self):
        # Lazy so importing this module needs no credentials and no network,
        # which keeps the engine importable in unit tests that inject a fake.
        if self._client is None:
            import boto3

            self._client = boto3.client("bedrock-runtime", region_name=self._region)
        return self._client

    def generate(self, prompt: str) -> str:
        kwargs = {
            "modelId": self._model_id,
            "messages": [{"role": "user", "content": [{"text": prompt}]}],
        }

        # The optional enhancement. Only Claude honours textFormat; enabling it
        # for a model that ignores it would return unconstrained text through an
        # API shape that promised structure, so this is a caller's deliberate
        # choice for a model known to support it, never a default.
        if self._enforce_schema:
            kwargs["outputConfig"] = {"textFormat": {"json": {"schema": self._schema_json}}}

        resp = self._bedrock().converse(**kwargs)

        # Converse returns output.message.content as a list of blocks; a plain
        # generation has one text block. Concatenate defensively.
        blocks = resp["output"]["message"]["content"]
        return "".join(b.get("text", "") for b in blocks)
