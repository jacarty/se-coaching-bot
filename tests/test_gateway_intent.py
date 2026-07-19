"""Intent classification (JAM-289 stage 3): the typed verdict and the
never-guess rule.

The classifier's accuracy is JAM-290's business (it needs real models and the
transcript ground truth); what belongs here is the deterministic contract:
valid JSON routes, fenced JSON routes, and every malformed or evasive output
lands on UNCLEAR rather than raising or guessing.
"""

import pytest

from se_coach.gateway.intent import Skill, classify
from tests.fakes import FakeModelClient


def test_valid_verdict_routes():
    model = FakeModelClient('{"skill": "qualify", "confidence": 0.92}')
    verdict = classify(model, "score the Meridian deal against MEDDPICC")
    assert verdict.skill is Skill.QUALIFY
    assert verdict.confidence == 0.92


def test_fenced_json_still_routes():
    # Models add fences despite instruction; a fence is not a reason to re-ask
    # the user.
    model = FakeModelClient('```json\n{"skill": "objection", "confidence": 0.8}\n```')
    assert classify(model, "help me with their pricing pushback").skill is Skill.OBJECTION


@pytest.mark.parametrize(
    "response",
    [
        "I think this is probably a qualification request.",  # prose, no JSON
        '{"skill": "empathy", "confidence": 0.9}',  # unknown skill
        '{"skill": "qualify"}',  # missing confidence
        '{"skill": "qualify", "confidence": 1.5}',  # out-of-range confidence
        '{"skill": "qualify", "confidence": 0.9, "note": "hi"}',  # extra key
        "",  # nothing at all
    ],
)
def test_malformed_verdicts_land_on_unclear(response):
    verdict = classify(FakeModelClient(response), "some request")
    assert verdict.skill is Skill.UNCLEAR
    assert verdict.confidence == 0.0


def test_unclear_is_a_first_class_verdict():
    model = FakeModelClient('{"skill": "unclear", "confidence": 0.3}')
    assert classify(model, "hello?").skill is Skill.UNCLEAR


def test_user_text_travels_in_the_user_channel():
    # The channel split at the seam: instruction in system, the (screened)
    # request in user, never concatenated.
    model = FakeModelClient('{"skill": "qualify", "confidence": 0.9}')
    classify(model, "qualify the Ashworth deal")
    assert model.last_user == "qualify the Ashworth deal"
    assert "qualify the Ashworth deal" not in (model.last_system or "")
    assert "route" in (model.last_system or "").lower()
