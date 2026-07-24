"""Grading-maths and dataset tests (JAM-290): the numbers that gate must be
tested code.

Everything here is offline: fabricated transcripts, fabricated predictions.
The model-calling layers are exercised by the graded harness itself; what the
pytest gate owns is the arithmetic those layers trust — a wrong recall
formula would corrupt every scorecard while looking exactly like a result.
"""

import json

import pytest

from evals.dataset import parse_transcript
from evals.grading import aggregate, grade_one
from se_coach.meddpicc import MeddpiccQualification

TRANSCRIPT = """---
transcript_id: t99
customer: Meridian Bank
vertical: banking
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: gap
  decision_criteria: covered
  decision_process: partial
  paper_process: covered
  identified_pain: covered
  champion: covered
  competition: covered
gaps:
  - element: economic_buyer
    severity: high
    note: no budget holder identified
  - element: decision_process
    severity: low
    note: process asserted, unconfirmed
expected_next_step: identify the budget holder
notes: fabricated for grading tests
---
SE: Thanks for the time today...
Customer: We want to reduce handling time.
"""


def _prediction(**scores: str) -> MeddpiccQualification:
    elements = (
        "metrics",
        "economic_buyer",
        "decision_criteria",
        "decision_process",
        "paper_process",
        "identified_pain",
        "champion",
        "competition",
    )
    body = {e: {"score": scores.get(e, "covered"), "finding": "x"} for e in elements}
    return MeddpiccQualification.model_validate_json(json.dumps(body))


@pytest.fixture()
def transcript():
    return parse_transcript(TRANSCRIPT)


def test_dataset_parse(transcript):
    assert transcript.transcript_id == "t99"
    assert transcript.body.startswith("SE: Thanks")
    assert transcript.gap_elements == {"economic_buyer", "decision_process"}
    assert transcript.severe_gap_elements == {"economic_buyer"}
    assert transcript.severities["decision_process"] == "low"


def test_perfect_prediction_grades_perfectly(transcript):
    grade = grade_one(transcript, _prediction(economic_buyer="gap", decision_process="partial"))
    assert grade.parsed_ok
    assert grade.agreement == 1.0
    assert grade.predicted_gaps == transcript.gap_elements


def test_agreement_counts_exact_score_matches(transcript):
    # economic_buyer caught but as partial (gt says gap): still a caught GAP,
    # but not an exact score agreement. 7/8 agree.
    grade = grade_one(transcript, _prediction(economic_buyer="partial", decision_process="partial"))
    assert grade.agreement == pytest.approx(7 / 8)
    assert "economic_buyer" in grade.predicted_gaps


def test_parse_failure_grades_as_caught_nothing(transcript):
    grade = grade_one(transcript, None)
    assert not grade.parsed_ok
    assert grade.agreement is None
    assert grade.predicted_gaps == frozenset()
    # ...which drags the aggregate down instead of being excluded from it.
    score = aggregate("m", [grade])
    assert score.schema_conformance == 0.0
    assert score.gap_recall == 0.0


def test_aggregate_pools_micro(transcript):
    perfect = grade_one(transcript, _prediction(economic_buyer="gap", decision_process="partial"))
    blind = grade_one(transcript, _prediction())  # scores everything covered
    score = aggregate("m", [perfect, blind])

    assert score.n == 2
    assert score.schema_conformance == 1.0
    # 4 true gaps pooled (2 per transcript), 2 caught.
    assert score.gap_recall == pytest.approx(0.5)
    # 1 of 2 pooled severe gaps caught.
    assert score.severe_gap_recall == pytest.approx(0.5)
    # blind predicted nothing, so precision pools to 2/2.
    assert score.gap_precision == pytest.approx(1.0)


def test_over_flagging_costs_precision_not_recall(transcript):
    paranoid = grade_one(
        transcript,
        _prediction(
            economic_buyer="gap",
            decision_process="gap",
            metrics="gap",
            champion="partial",
        ),
    )
    score = aggregate("m", [paranoid])
    assert score.gap_recall == 1.0
    assert score.gap_precision == pytest.approx(2 / 4)


def test_no_gap_transcript_recall_is_vacuously_perfect():
    clean = TRANSCRIPT.replace(
        """  economic_buyer: gap""", """  economic_buyer: covered"""
    ).replace("""  decision_process: partial""", """  decision_process: covered""")
    # strip the now-unreconciled gaps list
    clean = clean.replace(
        """gaps:
  - element: economic_buyer
    severity: high
    note: no budget holder identified
  - element: decision_process
    severity: low
    note: process asserted, unconfirmed""",
        "gaps: []",
    )
    transcript = parse_transcript(clean)
    grade = grade_one(transcript, _prediction())
    score = aggregate("m", [grade])
    assert score.gap_recall == 1.0
    assert score.gap_precision == 1.0
