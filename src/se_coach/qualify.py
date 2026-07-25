"""Parsing model text into a validated qualification (JAM-62).

The single, model-agnostic path that turns raw model text into a
MeddpiccQualification. It sits above the seam deliberately: because every model
returns text and this is the only parse, schema-conformance is measured the same
way for all of them.

The parse returns a Result, it does not merely raise. That is the design choice
that makes model eval (JAM-290) first-class. A parse failure is read by two
consumers with different needs:

  - the worker sees "no valid qualification formed" and posts a terminal reply
    (Case 1); it does not care why, only that it must apologise;
  - the eval harness sees "model X produced non-conforming output on transcript
    Y" and tallies it; a failure is data, not an exception to be caught as
    control flow.

A Result carries both outcomes without either consumer catching the other's
exceptions. It also carries the model_id, stamped by the engine from the seam's
identity, because a model comparison is meaningless without knowing which model
produced each result. The seam stays a dumb text pipe; the engine, which knows
which model it invoked, does the stamping.

Fence tolerance. Many models wrap JSON in a ```json ... ``` markdown fence even
when told not to; Claude models do it often, some every time. A fence is a
presentation habit, not a failure to produce the right structure, so the parse
strips one before validating — the same unwrap intent.classify already applies,
now shared from here so the engine and the eval treat model output identically
and every model iterated through the harness over time is judged on structure,
not on whether it fenced. If a caller ever needs to measure literal "no fence"
obedience, that is a separate, narrower check; conformance here means the
qualification was well-formed.
"""

import json
import re
from dataclasses import dataclass

from pydantic import ValidationError

from se_coach.meddpicc import MeddpiccQualification

# A single leading ```json / ``` fence and its closing partner. Non-greedy and
# anchored so it only unwraps an outer fence, never edits fenced content that
# might legitimately appear inside a string value.
_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def unwrap_fence(raw: str) -> str:
    """Strip one outer markdown code fence, if present. Otherwise unchanged.

    Shared by parse_qualification and intent.classify so fence handling lives
    in exactly one place. Idempotent on already-clean text.
    """
    match = _FENCE.match(raw.strip())
    return match.group(1) if match else raw


@dataclass(frozen=True)
class QualificationResult:
    """The outcome of one generate-and-parse, for both the worker and the eval.

    Exactly one of qualification / error is set. ok discriminates. model_id and
    raw are always present: the eval needs the model identity to compare, and
    raw is kept so a failed parse can be inspected (or, later, re-graded offline)
    without another model call. raw is the ORIGINAL text, fence and all, so the
    record shows exactly what the model emitted.
    """

    model_id: str
    raw: str
    qualification: MeddpiccQualification | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.qualification is not None


def parse_qualification(model_id: str, raw: str) -> QualificationResult:
    """Parse raw model text into a MeddpiccQualification, capturing failure.

    Two failure modes, both turned into a populated error rather than a raised
    exception, so the caller chooses whether to treat them as an apology (worker)
    or a tally (eval):

      - the text is not JSON at all (model wrapped it in prose);
      - the text is JSON but does not satisfy the schema (wrong shape, a score
        outside covered|partial|gap, a missing element, an unknown key).

    An outer code fence is stripped first (see unwrap_fence): it is a
    presentation habit, not a structural failure, and stripping it is what keeps
    conformance a measure of structure across every model the harness compares.
    The stored raw stays the original so a record shows what was actually
    emitted.
    """
    candidate = unwrap_fence(raw)
    try:
        qualification = MeddpiccQualification.model_validate_json(candidate)
    except ValidationError as exc:
        return QualificationResult(
            model_id=model_id, raw=raw, error=f"schema: {exc.error_count()} error(s)"
        )
    except (json.JSONDecodeError, ValueError) as exc:
        # Pydantic raises ValidationError for malformed JSON too, so this is a
        # belt-and-braces catch for anything that slips past as a plain decode
        # failure; kept distinct so the tally can tell "not JSON" from "wrong
        # shape".
        return QualificationResult(model_id=model_id, raw=raw, error=f"json: {exc}")

    return QualificationResult(model_id=model_id, raw=raw, qualification=qualification)


def build_enforcement_schema() -> str:
    """JSON schema string for Bedrock structured outputs (the enforce_schema path).

    Lifted from the pattern proven in fca-complaints-bot. Bedrock rejects any
    object node lacking additionalProperties: false, and Pydantic does not add it
    to nested models under $defs (here, MeddpiccElement), so the tree is walked.
    Only needed when a caller runs a Claude model with enforce_schema=True; the
    default text path never touches it.
    """
    schema = MeddpiccQualification.model_json_schema()
    _set_additional_properties_false(schema)
    return json.dumps(schema)


def _set_additional_properties_false(node: dict) -> None:
    """Recursively set additionalProperties: false on every object node.

    Walks properties, array items, and $defs, because Bedrock structured outputs
    rejects any object in the schema without it and Pydantic emits nested models
    under $defs without adding it.
    """
    if node.get("type") == "object":
        node["additionalProperties"] = False
        for prop in node.get("properties", {}).values():
            _set_additional_properties_false(prop)
    if "items" in node:
        _set_additional_properties_false(node["items"])
    for definition in node.get("$defs", {}).values():
        _set_additional_properties_false(definition)
