"""The model seam (JAM-62).

The single point where the engine calls a language model. Design B: the seam is
a uniform text pipe. Every model, whatever its family, is invoked the same way
and returns raw text.

  generate(system: str, user: str) -> str

The two-channel signature is the security posture expressed as a type. Trusted
policy (a skill rubric, the classifier instruction) travels in the system
channel; only screened user input travels in the user channel. A single-string
seam would force callers to concatenate the two, and the injection screen would
have no clean surface: the whole point of screening user text is that it never
gets to masquerade as instruction. The seam makes the right thing the only
expressible thing.

Parsing returned text into a MeddpiccQualification happens one layer up, in the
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
measured.

Model selection is not made here. The inference model id comes from SSM
(/se-coach/inference-model-id, written by Terraform) and is injected by the
caller, so evaluating a different model is a construction-time choice, not a code
change.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ModelClient(Protocol):
    """What the engine needs from a model: two channels in, text out, identity.

    A Protocol, so the fake and the Bedrock implementation relate by shape alone;
    a test never imports boto3. model_id is on the interface because the model
    eval must know which model produced a given result, and the engine stamps it
    from here rather than guessing.
    """

    @property
    def model_id(self) -> str: ...

    def generate(self, system: str, user: str) -> str: ...


class BedrockModelClient:
    """The real seam: one Converse call, its text flattened out.

    Converse (not invoke_model) because it is uniform across model families and
    carries the system channel natively (the top-level system field), so the
    channel split costs nothing to honour and swapping the injected model_id for
    an eval does not change this code.
    """

    def __init__(
        self,
        model_id: str,
        region: str = "eu-west-1",
        *,
        max_tokens: int = 2048,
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
        # A full eight-element MEDDPICC qualification with real findings runs
        # 500-900 tokens; a verbose model formatting one field per line can go
        # further. Bedrock's default max output is low enough to truncate that
        # mid-JSON, which surfaces as a schema/parse failure that is really an
        # unfinished response. 2048 leaves headroom for every skill's output
        # without being wasteful. Overridable per construction.
        self._max_tokens = max_tokens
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

    def generate(self, system: str, user: str) -> str:
        kwargs = {
            "modelId": self._model_id,
            "system": [{"text": system}],
            "messages": [{"role": "user", "content": [{"text": user}]}],
            # Without this, Bedrock's low default max output truncates a full
            # qualification mid-JSON — an incomplete response that then reads
            # as a parse failure. Room to finish is the honest fix, not
            # salvaging the fragment.
            "inferenceConfig": {"maxTokens": self._max_tokens},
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
