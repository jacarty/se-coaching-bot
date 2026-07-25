"""Checkpoint, record, and judge tests (JAM-290).

Offline, against fakes. These cover the machinery a long graded run depends
on: that a resumed run makes no repeat model calls, that a killed run leaves
a readable cache, that failures keep the raw excerpt that makes them
diagnosable, and that the judge cannot rate a `covered` score as a caught
gap.
"""

import json

import pytest

from evals import checkpoint
from evals.dataset import parse_transcript
from evals.qualification import TranscriptRecord, _judge_transcript, grade_model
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
"""

RUBRIC = "FAKE RUBRIC"


def _qualification_json(**scores: str) -> str:
    body = {e: {"score": scores.get(e, "covered"), "finding": f"{e} finding"} for e in ELEMENTS}
    return json.dumps(body)


@pytest.fixture()
def transcript():
    return parse_transcript(TRANSCRIPT)


@pytest.fixture()
def cache_path(tmp_path, monkeypatch):
    path = tmp_path / "qualification.jsonl"
    monkeypatch.setattr(checkpoint, "QUALIFICATION_CACHE", path)
    return path


# --- checkpoint --------------------------------------------------------------


def test_append_and_load_round_trip(cache_path):
    record = TranscriptRecord(
        model_id="m1",
        transcript_id="t99",
        parsed_ok=True,
        parse_error=None,
        raw_excerpt="{}",
        agreement=1.0,
    )
    checkpoint.append(record, cache_path)
    loaded = checkpoint.load(cache_path)

    assert "m1|t99" in loaded
    assert loaded["m1|t99"]["agreement"] == 1.0


def test_truncated_final_line_is_survivable(cache_path):
    record = TranscriptRecord(
        model_id="m1",
        transcript_id="t01",
        parsed_ok=True,
        parse_error=None,
        raw_excerpt="{}",
        agreement=1.0,
    )
    checkpoint.append(record, cache_path)
    # Simulate a process killed mid-write on the next record.
    with cache_path.open("a", encoding="utf-8") as handle:
        handle.write('{"model_id": "m1", "transcript_i')

    loaded = checkpoint.load(cache_path)
    assert list(loaded) == ["m1|t01"]


def test_missing_cache_is_empty_not_an_error(tmp_path):
    assert checkpoint.load(tmp_path / "nope.jsonl") == {}


# --- resume ------------------------------------------------------------------


def test_resume_skips_model_calls(transcript, cache_path):
    model = FakeModelClient(_qualification_json(economic_buyer="gap"), model_id="m1")

    first, records = grade_model(model, [transcript], rubric=RUBRIC, cache={})
    assert model.calls == 1
    assert first.schema_conformance == 1.0

    cache = checkpoint.load(cache_path)
    second, _ = grade_model(model, [transcript], rubric=RUBRIC, cache=cache)

    # No further call, and the rebuilt aggregate matches the original.
    assert model.calls == 1
    assert second.gap_recall == first.gap_recall
    assert second.mean_agreement == first.mean_agreement
    assert records[0].caught == ["economic_buyer"]


def test_progress_callback_reports_each_transcript(transcript, cache_path):
    seen = []
    model = FakeModelClient(_qualification_json(), model_id="m1")
    grade_model(
        model,
        [transcript],
        rubric=RUBRIC,
        cache={},
        on_progress=lambda *args: seen.append(args),
    )
    assert seen == [("m1", 1, 1, "t99", "ok")]


# --- records -----------------------------------------------------------------


def test_failure_record_keeps_the_raw_excerpt(transcript, cache_path):
    model = FakeModelClient("Certainly! Here is the qualification: {oops", model_id="m1")
    score, records = grade_model(model, [transcript], rubric=RUBRIC, cache={})

    assert score.schema_conformance == 0.0
    record = records[0]
    assert not record.parsed_ok
    assert record.parse_error
    # The diagnostic that a bare conformance number cannot give you.
    assert "Certainly!" in record.raw_excerpt


def test_record_carries_the_repair_label(transcript, cache_path):
    # The tidiness metric is only as good as this field. It was once printed
    # correctly from the parse result while every stored record said "none",
    # so the console looked right and the scorecard was silently wrong; this
    # asserts the label survives all the way into the persisted record.
    fenced = "```json\n" + _qualification_json(economic_buyer="gap") + "\n```"
    model = FakeModelClient(fenced, model_id="m1")
    _, records = grade_model(model, [transcript], rubric=RUBRIC, cache={})

    assert records[0].parsed_ok
    assert records[0].repair == "outer_fence"
    # ...and it round-trips through the checkpoint, which the resume path reads.
    assert checkpoint.load(cache_path)["m1|t99"]["repair"] == "outer_fence"


def test_clean_output_records_no_repair(transcript, cache_path):
    model = FakeModelClient(_qualification_json(), model_id="m1")
    _, records = grade_model(model, [transcript], rubric=RUBRIC, cache={})
    assert records[0].repair == "none"


def test_record_holds_per_element_truth_and_prediction(transcript, cache_path):
    model = FakeModelClient(_qualification_json(economic_buyer="gap"), model_id="m1")
    _, records = grade_model(model, [transcript], rubric=RUBRIC, cache={})

    elements = records[0].elements
    assert elements["economic_buyer"] == {
        "truth": "gap",
        "predicted": "gap",
        "finding": "economic_buyer finding",
    }
    assert elements["decision_process"]["truth"] == "partial"
    assert elements["decision_process"]["predicted"] == "covered"
    assert records[0].missed == ["decision_process"]


# --- judge -------------------------------------------------------------------


def test_judge_sees_scores_not_just_findings(transcript):
    judge = FakeModelClient('{"economic_buyer": "identified", "decision_process": "missed"}')
    qualification = MeddpiccQualification.model_validate_json(
        _qualification_json(economic_buyer="gap")
    )
    verdict, error = _judge_transcript(judge, transcript, qualification)

    assert error is None
    assert verdict == {"economic_buyer": True, "decision_process": False}
    # The score is in the judge's user channel; without it the judge rates
    # "covered" findings as identifications and the rate pins to 1.00.
    assert "model_score" in judge.last_user
    assert "covered" in judge.last_user


def test_judge_instruction_forbids_covered_as_identified(transcript):
    judge = FakeModelClient('{"economic_buyer": "missed", "decision_process": "missed"}')
    qualification = MeddpiccQualification.model_validate_json(_qualification_json())
    _judge_transcript(judge, transcript, qualification)
    assert "covered" in judge.last_system
    assert "definition a miss" in judge.last_system


def test_prose_wrapped_judge_verdict_is_recovered(transcript):
    judge = FakeModelClient(
        'Here is my assessment:\n```json\n{"economic_buyer": "identified", '
        '"decision_process": "identified"}\n```\nHope that helps.'
    )
    qualification = MeddpiccQualification.model_validate_json(
        _qualification_json(economic_buyer="gap", decision_process="partial")
    )
    verdict, error = _judge_transcript(judge, transcript, qualification)

    assert error is None
    assert verdict == {"economic_buyer": True, "decision_process": True}


def test_unrecoverable_judge_output_is_recorded_not_counted(transcript):
    judge = FakeModelClient("I think the model did quite well overall, honestly.")
    qualification = MeddpiccQualification.model_validate_json(
        _qualification_json(economic_buyer="gap")
    )
    verdict, error = _judge_transcript(judge, transcript, qualification)

    assert verdict is None
    assert error and "quite well" in error
