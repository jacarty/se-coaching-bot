"""Intent classification (JAM-289 stage 3): natural language -> skill.

The bot has no command syntax; a request like "how do I push back on the
pricing objection Meridian raised" has to route to a skill before RBAC can ask
whether this role may use it. That routing is a single structured model call
through the same seam the engine uses, which buys three things: the classifier
is fakeable in tests exactly like the engine's model, the channel split holds
(instruction in system, screened user text in user), and classification
accuracy becomes a measurable eval dimension (JAM-290) because the verdict is
a typed contract, not a vibe.

UNCLEAR is a first-class outcome, not a failure mode. The settled rule is
"a clarifying reply, never a guess": a verdict that does not parse, names an
unknown skill, or says unclear all land on Skill.UNCLEAR, and the pipeline
turns that into a question back to the user. Misrouting a qualification into
objection handling is worse than asking; the cheap model call is not asked to
be clever, only honest.
"""

import json
import re
from enum import StrEnum

from pydantic import BaseModel, Field, ValidationError

from se_coach.model import ModelClient


class Skill(StrEnum):
    """The four skills plus the honest "I don't know". Values double as RBAC
    action ids (rbac.MATRIX keys), so classification output feeds the role
    check without a mapping layer."""

    QUALIFY = "qualify"
    OBJECTION = "objection"
    POSITION = "position"
    DEMO_PLAN = "demo_plan"
    UNCLEAR = "unclear"


class IntentVerdict(BaseModel):
    """The classifier's contract: a skill and how sure it was.

    confidence is recorded to the audit for later eval calibration; it is NOT
    thresholded in the pipeline yet. Choosing a cut-off before JAM-290 has
    measured the classifier would be inventing a number; until then the model
    says unclear or it commits.
    """

    model_config = {"extra": "forbid"}

    skill: Skill
    confidence: float = Field(ge=0.0, le=1.0)


_SYSTEM = """You route requests for an SE coaching assistant to exactly one skill.

Skills:
- qualify: score a sales conversation or deal against MEDDPICC; find qualification gaps.
- objection: help handle a customer objection.
- position: competitive positioning against a named or implied competitor.
- demo_plan: plan or structure a product demo.
- unclear: the request does not clearly fit one skill above. When in doubt, choose unclear.

Respond with ONLY a JSON object, no prose, no code fence:
{"skill": "<one of: qualify|objection|position|demo_plan|unclear>", "confidence": <0.0-1.0>}"""

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")


def classify(model: ModelClient, screened_text: str) -> IntentVerdict:
    """One model call, one parse, no exceptions escape.

    Every failure path returns UNCLEAR at confidence 0.0 rather than raising:
    the pipeline's contract is that classification always yields a verdict,
    and an unparseable verdict means the model did not commit to a skill,
    which is exactly what UNCLEAR encodes. Fences are stripped before parsing
    because models add them despite instruction, and a fence is not a reason
    to re-ask the user.
    """
    raw = model.generate(_SYSTEM, screened_text)
    cleaned = _FENCE.sub("", raw.strip())
    try:
        return IntentVerdict.model_validate_json(cleaned)
    except (ValidationError, json.JSONDecodeError, ValueError):
        return IntentVerdict(skill=Skill.UNCLEAR, confidence=0.0)
