"""Harness entry logic (JAM-290, extended for JAM-294).

Two pure functions in evals/run.py decide what a run does and whether it
passed, and both got more complicated when sections became selectable. A
partial run that silently thresholds nothing looks identical to a clean full
run in CI, so the "sections that did not run contribute nothing" rule is
worth pinning rather than trusting.

The model-calling path is not tested here; it is exercised by an actual run.
"""

import pytest

from evals.run import MAX_THRESHOLDS, SECTIONS, THRESHOLDS, _apply_thresholds, _sections

PRIMARY = "eu.anthropic.claude-haiku-4-5-20251001-v1:0"


def _healthy_qualification(model_id: str = PRIMARY) -> dict:
    return {"model_id": model_id, "schema_conformance": 1.0, "gap_recall": 0.9}


def _healthy_answers(model_id: str = PRIMARY) -> dict:
    return {
        "model_id": model_id,
        "mean_coverage": 0.95,
        "refusal_correctness": 1.0,
        "mean_trap_rate": 0.10,
        "pooled_invention_rate": 0.04,
        "grounding_failure_rate": 0.0,
        "judge_agreement": 0.93,
    }


def _results(**sections) -> dict:
    return {"primary_model": PRIMARY, **sections}


# --- Section selection -------------------------------------------------------


def test_no_only_argument_runs_everything():
    assert _sections(None) == list(SECTIONS)


def test_a_single_section_is_selectable():
    assert _sections("answer-quality") == ["answer-quality"]


def test_sections_come_back_in_canonical_order():
    """So a scorecard's sections field compares between runs however it was
    typed."""
    assert _sections("answer-quality,classification") == ["classification", "answer-quality"]


def test_whitespace_and_empties_are_tolerated():
    assert _sections(" retrieval , , qualification ") == ["retrieval", "qualification"]


def test_an_unknown_section_stops_the_run():
    """Failing fast beats running three of four sections and reporting a green
    partial as though it were the full set."""
    with pytest.raises(SystemExit) as exc:
        _sections("answer-qualtiy")
    assert "answer-qualtiy" in str(exc.value)


# --- Thresholds --------------------------------------------------------------


def test_a_healthy_full_run_has_no_breaches():
    results = _results(
        qualification=[_healthy_qualification()],
        classification={"accuracy": 0.95},
        retrieval={"mean_precision": 0.8},
        answer_quality=[_healthy_answers()],
    )
    assert _apply_thresholds(results) == []


def test_minima_and_maxima_both_fire():
    """The two answer axes are lower-is-better, so they need the opposite
    comparison from everything else."""
    results = _results(
        qualification=[_healthy_qualification()],
        classification={"accuracy": 0.95},
        retrieval={"mean_precision": 0.8},
        answer_quality=[
            {
                "model_id": PRIMARY,
                "mean_coverage": 0.30,
                "refusal_correctness": 0.0,
                "mean_trap_rate": 0.80,
                "pooled_invention_rate": 0.40,
                "grounding_failure_rate": 0.50,
                "judge_agreement": 0.40,
            }
        ],
    )
    breaches = _apply_thresholds(results)

    assert any("answer_coverage" in b and "below" in b for b in breaches)
    assert any("refusal_correctness" in b and "below" in b for b in breaches)
    assert any("answer_trap_rate" in b and "above" in b for b in breaches)
    assert any("answer_invention_rate" in b and "above" in b for b in breaches)
    assert any("grounding_failure_rate" in b and "above" in b for b in breaches)
    assert any("judge_agreement" in b and "below" in b for b in breaches)


def test_a_section_that_did_not_run_is_not_thresholded():
    """The --only case. A calibration run of answer quality alone must not fail
    for a schema conformance it never measured."""
    results = _results(answer_quality=[_healthy_answers()])
    assert _apply_thresholds(results) == []


def test_a_section_that_did_not_run_cannot_hide_a_breach_in_one_that_did():
    results = _results(answer_quality=[dict(_healthy_answers(), pooled_invention_rate=0.9)])
    breaches = _apply_thresholds(results)

    assert len(breaches) == 1
    assert "answer_invention_rate" in breaches[0]


def test_a_single_judge_run_does_not_gate_on_agreement():
    """judge_agreement is None when no secondary ran. Nothing was measured, so
    there is nothing to gate — and defaulting it to zero would fail every
    single-judge run for the absence of a comparison it never asked for."""
    answers = dict(_healthy_answers())
    answers["judge_agreement"] = None

    assert _apply_thresholds(_results(answer_quality=[answers])) == []


def test_only_the_primary_model_is_thresholded():
    """Comparison models are measurements, not commitments; a weak one failing
    the run would punish curiosity."""
    results = _results(
        answer_quality=[
            _healthy_answers(),
            {
                "model_id": "some.other.model",
                "mean_coverage": 0.01,
                "refusal_correctness": 0.0,
                "mean_trap_rate": 1.0,
                "pooled_invention_rate": 1.0,
                "grounding_failure_rate": 1.0,
                "judge_agreement": 0.0,
            },
        ]
    )
    assert _apply_thresholds(results) == []


def test_a_run_whose_primary_is_absent_thresholds_nothing():
    """--models without the primary in the list. Nothing to threshold is not
    the same as everything failing."""
    results = _results(answer_quality=[_healthy_answers("some.other.model")])
    assert _apply_thresholds(results) == []


def test_every_threshold_name_is_reachable():
    """Guards a table entry outliving the metric it thresholded — a threshold
    nothing computes is a silent no-op that reads as a check."""
    results = _results(
        qualification=[{"model_id": PRIMARY, "schema_conformance": 0.0, "gap_recall": 0.0}],
        classification={"accuracy": 0.0},
        retrieval={"mean_precision": 0.0},
        answer_quality=[
            {
                "model_id": PRIMARY,
                "mean_coverage": 0.0,
                "refusal_correctness": 0.0,
                "mean_trap_rate": 1.0,
                "pooled_invention_rate": 1.0,
                "grounding_failure_rate": 1.0,
                "judge_agreement": 0.0,
            }
        ],
    )
    breaches = _apply_thresholds(results)

    assert len(breaches) == len(THRESHOLDS) + len(MAX_THRESHOLDS)
