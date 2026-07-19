"""Engine tests (JAM-62 Phase 1a): the skill execution layer, offline.

What belongs here: the channel split at the engine's own model call (rubric
in system, cleared text in user), the reply formatting contract, the honest
parse-failure reply that leaks no raw model text into Slack, and the honest
Phase 2 reply. Qualification CONTENT quality is JAM-290's business.
"""

import json

from se_coach.engine import format_qualification, respond
from se_coach.gateway.intent import Skill
from se_coach.gateway.pipeline import Cleared
from se_coach.meddpicc import MeddpiccQualification
from tests.fakes import FakeModelClient

ELEMENTS = (
    "metrics",
    "economic_buyer",
    "decision_criteria",
    "decision_process",
    "paper_process",
    "identified_pain",
    "champion",
    "competition",
)

RUBRIC = "FAKE RUBRIC: covered means evidenced; partial means weak; gap means absent."


def _cleared(skill: Skill = Skill.QUALIFY, text: str = "qualify this deal") -> Cleared:
    return Cleared(skill=skill, text=text, role="se", user_id="U0100SE001")


def _qualification_json(**overrides: str) -> str:
    body = {name: {"score": "covered", "finding": "established"} for name in ELEMENTS}
    for name, score in overrides.items():
        body[name] = {"score": score, "finding": "needs work"}
    return json.dumps(body)


def test_qualify_happy_path():
    model = FakeModelClient(_qualification_json(), model_id="claude-sonnet-4-6")
    reply = respond(_cleared(), model, RUBRIC)

    assert reply.reaction == "white_check_mark"
    assert "MEDDPICC qualification" in reply.text
    assert "Economic Buyer" in reply.text
    assert "claude-sonnet-4-6" in reply.text


def test_rubric_in_system_cleared_text_in_user():
    # The channel split at the engine's call: policy never mixes into the
    # user channel, user text never becomes instruction.
    model = FakeModelClient(_qualification_json())
    cleared = _cleared(text="the Meridian conversation, [REDACTED:person_name] is champion")
    respond(cleared, model, RUBRIC)

    assert RUBRIC in model.last_system
    assert model.last_user == cleared.text
    assert cleared.text not in model.last_system


def test_gaps_surface_in_focus_list():
    model = FakeModelClient(_qualification_json(paper_process="gap", champion="partial"))
    reply = respond(_cleared(), model, RUBRIC)

    assert "Focus next:" in reply.text
    assert "Paper Process" in reply.text.split("Focus next:")[1]
    assert "Champion" in reply.text.split("Focus next:")[1]


def test_fully_covered_has_no_focus_list():
    model = FakeModelClient(_qualification_json())
    reply = respond(_cleared(), model, RUBRIC)
    assert "Focus next:" not in reply.text


def test_parse_failure_is_honest_and_leaks_nothing():
    raw = "Sure! Here's my analysis: the deal looks SECRET-INTERNAL-TOKEN great."
    model = FakeModelClient(raw)
    reply = respond(_cleared(), model, RUBRIC)

    assert reply.reaction == "x"
    assert "couldn't form a valid result" in reply.text
    # The model's raw text goes to the log and the eval tally, never to Slack.
    assert "SECRET-INTERNAL-TOKEN" not in reply.text


def test_phase_2_skills_answer_honestly():
    model = FakeModelClient("should never be called")
    reply = respond(_cleared(skill=Skill.OBJECTION), model, RUBRIC)

    assert reply.reaction == "construction"
    assert "objection-handling" in reply.text
    # No model call for a skill that does not exist yet.
    assert model.calls == 0


def test_format_renders_all_eight_elements():
    qualification = MeddpiccQualification.model_validate_json(_qualification_json())
    text = format_qualification(qualification, "any-model")
    for label in (
        "Metrics",
        "Economic Buyer",
        "Decision Criteria",
        "Decision Process",
        "Paper Process",
        "Identified Pain",
        "Champion",
        "Competition",
    ):
        assert label in text
