"""Checkpoint, record, and judge tests (JAM-290, extended for JAM-295).

Offline, against fakes. These cover the machinery a long graded run depends
on: that a resumed run makes no repeat model calls, that a killed run leaves
a readable cache, that failures keep the raw excerpt that makes them
diagnosable, that the judge cannot rate a `covered` score as a caught gap,
and that a cached verdict is only ever replayed for the judge and prompt that
produced it.
"""

import json

import pytest

from evals import checkpoint, qualification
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

# The judge is asked about both of t99's known gaps, so a verdict of one
# "identified" and one "missed" is a judged rate of 0.5 — a figure distinct
# from both 0.0 and None, which is what the replay tests below turn on.
JUDGE_HALF = '{"economic_buyer": "identified", "decision_process": "missed"}'
JUDGE_NONE = '{"economic_buyer": "missed", "decision_process": "missed"}'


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
        judge_model="judge-a",
        judge_config="abc123abc123",
    )
    checkpoint.append(record, cache_path)
    loaded = checkpoint.load(cache_path)

    # The key shape is asserted literally rather than rebuilt with
    # checkpoint.key: this test is the one place the field ORDER is pinned,
    # and rebuilding it from the same tuple the code uses would pass whatever
    # that tuple said.
    assert "m1|judge-a|abc123abc123|t99" in loaded
    assert loaded["m1|judge-a|abc123abc123|t99"]["agreement"] == 1.0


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
    assert list(loaded) == ["m1|||t01"]


def test_missing_cache_is_empty_not_an_error(tmp_path):
    assert checkpoint.load(tmp_path / "nope.jsonl") == {}


def test_records_predating_the_judge_fields_are_skipped(cache_path):
    # Written before judge_model and judge_config existed. It cannot be keyed,
    # so it is re-run rather than misread as belonging to whichever judge the
    # current run happens to be using. This is why the change needs no
    # migration.
    cache_path.write_text(
        json.dumps({"model_id": "m1", "transcript_id": "t99", "agreement": 1.0}) + "\n",
        encoding="utf-8",
    )
    assert checkpoint.load(cache_path) == {}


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


def test_graded_resume_skips_both_model_and_judge(transcript, cache_path):
    # The complement of the three tests below: same judge, same prompt, so the
    # cache SHOULD hit. Without this, a key that never matched anything would
    # satisfy all of them.
    model = FakeModelClient(_qualification_json(economic_buyer="gap"), model_id="m1")
    judge = FakeModelClient(JUDGE_HALF, model_id="judge-a")

    first, _ = grade_model(model, [transcript], judge=judge, rubric=RUBRIC, cache={})
    cache = checkpoint.load(cache_path)
    second, _ = grade_model(model, [transcript], judge=judge, rubric=RUBRIC, cache=cache)

    assert model.calls == 1
    assert judge.calls == 1
    assert first.judged_gap_identification == 0.5
    assert second.judged_gap_identification == 0.5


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


# --- judge-aware caching (JAM-295) -------------------------------------------


def test_switching_judge_misses_the_cache(transcript, cache_path):
    # The bug this closes: the key ignored the judge, so a second run under a
    # different judge replayed the first judge's verdicts and reported them
    # under the new judge's name. Wrong, not absent — and the run that would
    # have caught it was itself the replay.
    model = FakeModelClient(_qualification_json(economic_buyer="gap"), model_id="m1")
    judge_a = FakeModelClient(JUDGE_HALF, model_id="judge-a")
    judge_b = FakeModelClient(JUDGE_NONE, model_id="judge-b")

    first, _ = grade_model(model, [transcript], judge=judge_a, rubric=RUBRIC, cache={})
    cache = checkpoint.load(cache_path)
    second, _ = grade_model(model, [transcript], judge=judge_b, rubric=RUBRIC, cache=cache)

    assert judge_b.calls == 1
    assert model.calls == 2
    # judge-b's verdict, not judge-a's replayed under judge-b's name.
    assert first.judged_gap_identification == 0.5
    assert second.judged_gap_identification == 0.0


def test_editing_the_judge_prompt_misses_the_cache(transcript, cache_path, monkeypatch):
    # Same judge, different rubric wording. The verdicts on record were
    # reached under instructions that no longer exist, so they are not this
    # run's verdicts however identical the model id looks.
    model = FakeModelClient(_qualification_json(economic_buyer="gap"), model_id="m1")
    judge = FakeModelClient(JUDGE_HALF, model_id="judge-a")

    grade_model(model, [transcript], judge=judge, rubric=RUBRIC, cache={})
    cache = checkpoint.load(cache_path)

    monkeypatch.setattr(qualification, "JUDGE_CONFIG", "0000deadbeef")
    grade_model(model, [transcript], judge=judge, rubric=RUBRIC, cache=cache)

    assert model.calls == 2
    assert judge.calls == 2


def test_ungraded_run_cannot_satisfy_a_graded_one(transcript, cache_path):
    # The quieter half of the same bug. An ungraded run cached a record with
    # no verdict; a later graded run found it, called no judge, and reported
    # judged_gap_identification as None with nothing on the record to say why.
    model = FakeModelClient(_qualification_json(economic_buyer="gap"), model_id="m1")
    ungraded, _ = grade_model(model, [transcript], rubric=RUBRIC, cache={})
    assert ungraded.judged_gap_identification is None

    judge = FakeModelClient(JUDGE_HALF, model_id="judge-a")
    cache = checkpoint.load(cache_path)
    graded, _ = grade_model(model, [transcript], judge=judge, rubric=RUBRIC, cache=cache)

    assert model.calls == 2
    assert judge.calls == 1
    assert graded.judged_gap_identification == 0.5


def test_ungraded_record_carries_empty_judge_fields(transcript, cache_path):
    model = FakeModelClient(_qualification_json(economic_buyer="gap"), model_id="m1")
    _, records = grade_model(model, [transcript], rubric=RUBRIC, cache={})

    # Empty rather than a sentinel string: nothing judged this transcript, so
    # there is no judge and no prompt to name.
    assert records[0].judge_model == ""
    assert records[0].judge_config == ""


def test_graded_record_names_its_judge_and_prompt(transcript, cache_path):
    model = FakeModelClient(_qualification_json(economic_buyer="gap"), model_id="m1")
    judge = FakeModelClient(JUDGE_HALF, model_id="judge-a")
    _, records = grade_model(model, [transcript], judge=judge, rubric=RUBRIC, cache={})

    assert records[0].judge_model == "judge-a"
    assert records[0].judge_config == qualification.JUDGE_CONFIG
    # ...and it round-trips, which is what the resume path reads.
    stored = checkpoint.load(cache_path)
    assert f"m1|judge-a|{qualification.JUDGE_CONFIG}|t99" in stored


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
    assert checkpoint.load(cache_path)["m1|||t99"]["repair"] == "outer_fence"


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
    judge = FakeModelClient(JUDGE_HALF)
    qualification_result = MeddpiccQualification.model_validate_json(
        _qualification_json(economic_buyer="gap")
    )
    verdict, error = _judge_transcript(judge, transcript, qualification_result)

    assert error is None
    assert verdict == {"economic_buyer": True, "decision_process": False}
    # The score is in the judge's user channel; without it the judge rates
    # "covered" findings as identifications and the rate pins to 1.00.
    assert "model_score" in judge.last_user
    assert "covered" in judge.last_user


def test_judge_instruction_forbids_covered_as_identified(transcript):
    judge = FakeModelClient(JUDGE_NONE)
    qualification_result = MeddpiccQualification.model_validate_json(_qualification_json())
    _judge_transcript(judge, transcript, qualification_result)
    assert "covered" in judge.last_system
    assert "definition a miss" in judge.last_system


def test_prose_wrapped_judge_verdict_is_recovered(transcript):
    judge = FakeModelClient(
        'Here is my assessment:\n```json\n{"economic_buyer": "identified", '
        '"decision_process": "identified"}\n```\nHope that helps.'
    )
    qualification_result = MeddpiccQualification.model_validate_json(
        _qualification_json(economic_buyer="gap", decision_process="partial")
    )
    verdict, error = _judge_transcript(judge, transcript, qualification_result)

    assert error is None
    assert verdict == {"economic_buyer": True, "decision_process": True}


def test_unrecoverable_judge_output_is_recorded_not_counted(transcript):
    judge = FakeModelClient("I think the model did quite well overall, honestly.")
    qualification_result = MeddpiccQualification.model_validate_json(
        _qualification_json(economic_buyer="gap")
    )
    verdict, error = _judge_transcript(judge, transcript, qualification_result)

    assert verdict is None
    assert error and "quite well" in error
