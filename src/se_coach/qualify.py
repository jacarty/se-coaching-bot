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

Extraction and repair, and why they are recorded rather than hidden. Models
wrap their JSON in habits the instruction told them not to use: a markdown
fence, a sentence of preamble, a closing "hope this helps". Those are
presentation, not a failure to produce the right structure, and a production
bot that threw them away would be brittle for no gain. So the parse tries a
short ladder of candidates — as emitted, outer fence stripped, any fenced block,
first-brace-to-last-brace — and stops at the first that validates.

Crucially it RECORDS which rung worked, in `repair`. Conformance then means
"a valid qualification was obtained", and cleanliness (repair == NONE) stays
separately visible, so a model that needs unwrapping every time is
distinguishable from one that never does. Hiding the repair would make every
model look equally well-behaved; refusing to repair would let presentation
habits masquerade as incapability. Recording it measures both honestly, and it
keeps working as new models are iterated through the harness over time.

The error string is deliberately specific. Pydantic raises ValidationError for
malformed JSON as well as for a wrong shape, so a bare error count cannot tell
"the response was cut off" from "a score was outside the vocabulary" — a
distinction three separate debugging rounds turned out to depend on. The type
and location of the first error now travel with the failure.
"""

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum

from pydantic import ValidationError

from se_coach.meddpicc import MeddpiccQualification


class Repair(StrEnum):
    """How much unwrapping the model's output needed before it would validate.

    Ordered by increasing distance from the instruction ("ONLY a JSON object,
    no prose, no code fence"), so it doubles as a per-model tidiness scale.
    """

    NONE = "none"  # emitted exactly what was asked for
    OUTER_FENCE = "outer_fence"  # wrapped in ```json ... ```
    EMBEDDED_FENCE = "embedded_fence"  # fence with prose before and/or after it
    BRACE_SPAN = "brace_span"  # bare JSON embedded in surrounding text


# An outer fence and its closing partner, anchored: the whole response is the
# fenced block. Non-greedy so it never eats content inside the block.
_OUTER_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)

# The same block found anywhere in the response, for the chatty case where the
# model adds a preamble or a sign-off around it.
_ANY_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def unwrap_fence(raw: str) -> str:
    """Strip one outer markdown code fence, if present. Otherwise unchanged.

    Kept as the narrow, predictable helper that intent.classify shares, so
    fence handling lives in one place. Idempotent on already-clean text.
    """
    match = _OUTER_FENCE.match(raw.strip())
    return match.group(1) if match else raw


def _candidates(raw: str) -> Iterator[tuple[str, Repair]]:
    """Yield parse candidates, cleanest first, each labelled with its repair.

    A generator so the liberal rungs are never reached when the model behaved:
    the common case costs one regex miss and stops.
    """
    stripped = raw.strip()
    yield stripped, Repair.NONE

    outer = _OUTER_FENCE.match(stripped)
    if outer:
        yield outer.group(1), Repair.OUTER_FENCE
        return  # a well-formed outer fence makes the looser rungs redundant

    embedded = _ANY_FENCE.search(stripped)
    if embedded:
        yield embedded.group(1), Repair.EMBEDDED_FENCE

    start, end = stripped.find("{"), stripped.rfind("}")
    if start != -1 and end > start:
        yield stripped[start : end + 1], Repair.BRACE_SPAN


def _describe(exc: ValidationError) -> str:
    """First error's type and location, so a failure is diagnosable at a glance.

    'json_invalid' means the text was never JSON (truncated, or prose with no
    block we could find); anything else is a genuine shape violation, and the
    location names the offending element.
    """
    first = exc.errors()[0]
    kind = first.get("type", "unknown")
    location = ".".join(str(p) for p in first.get("loc", ())) or "-"
    detail = first.get("msg", "")
    return f"{kind} at {location}: {detail} ({exc.error_count()} error(s))"


@dataclass(frozen=True)
class QualificationResult:
    """The outcome of one generate-and-parse, for both the worker and the eval.

    Exactly one of qualification / error is set. ok discriminates. model_id and
    raw are always present: the eval needs the model identity to compare, and
    raw is kept so a failed parse can be inspected (or, later, re-graded offline)
    without another model call. raw is the ORIGINAL text, wrapper and all, so a
    record shows exactly what the model emitted. repair says how much unwrapping
    was needed to get there.
    """

    model_id: str
    raw: str
    qualification: MeddpiccQualification | None = None
    error: str | None = None
    repair: Repair = Repair.NONE

    @property
    def ok(self) -> bool:
        return self.qualification is not None

    @property
    def clean(self) -> bool:
        """True when the model emitted exactly what the instruction asked for."""
        return self.ok and self.repair is Repair.NONE


def parse_qualification(model_id: str, raw: str) -> QualificationResult:
    """Parse raw model text into a MeddpiccQualification, capturing failure.

    Walks the candidate ladder and returns the first that validates, recording
    the repair it needed. If none validate, the reported error is the one from
    the CLEANEST candidate: that is the honest description of what the model
    actually produced, rather than an artefact of the most liberal salvage
    attempt.
    """
    first_error: str | None = None

    for candidate, repair in _candidates(raw):
        try:
            qualification = MeddpiccQualification.model_validate_json(candidate)
        except ValidationError as exc:
            if first_error is None:
                first_error = _describe(exc)
            continue
        except (json.JSONDecodeError, ValueError) as exc:
            if first_error is None:
                first_error = f"json: {exc}"
            continue
        return QualificationResult(
            model_id=model_id, raw=raw, qualification=qualification, repair=repair
        )

    return QualificationResult(
        model_id=model_id, raw=raw, error=first_error or "no parse candidate found"
    )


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
