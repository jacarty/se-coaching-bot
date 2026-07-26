"""Answer-quality harness, offline half (JAM-294).

Everything here runs without a model or a network: judge-response parsing, the
engine instrumentation, prompt construction, and cache rehydration. Those are
where the harness can be wrong quietly — a judge verdict silently dropped
looks exactly like a model that missed a point, and the aggregate cannot tell
you which happened.

The model-calling path is not tested here. It is exercised by an actual run,
and a test that faked both the engine and both judges would only assert that
the wiring calls what it calls.
"""

import hashlib
import json

import pytest

from evals.answer_quality import (
    JudgeVerdicts,
    _combine_errors,
    _coverage_user,
    _grade_from_record,
    _grounding_user,
    _Observed,
    _parse_coverage,
    _parse_grounding,
    _secondary_agreement,
    _source_key,
)
from evals.scenarios import EvalScenario, ExpectedPoint, Trap
from se_coach.retrieval import RetrievedChunk


def _scenario(expect_refusal: bool = False) -> EvalScenario:
    return EvalScenario(
        scenario_id="obj01",
        skill="objection",
        theme="out-of-corpus" if expect_refusal else "security-data",
        customer="Meridian Bank",
        request="their CISO says they can't send data to a third-party service",
        points=(
            ExpectedPoint(id="p1", point="reframes to deployment choice"),
            ExpectedPoint(id="p2", point="names Private Deployment"),
        ),
        traps=(
            Trap(id="x1", trap="argues zero retention is just as safe", why="loses the CISO"),
            Trap(id="x2", trap="invents a certification", why="checkable and material"),
        ),
        grounding_sources=("kb/objections/objection-handling.md",),
        expect_refusal=expect_refusal,
        notes="",
    )


def _chunk(name: str, score: float = 0.5, text: str = "body") -> RetrievedChunk:
    return RetrievedChunk(uri=f"s3://corpus-bucket/kb/{name}", score=score, text=text)


# --- Judge response parsing --------------------------------------------------


VALID_COVERAGE = json.dumps(
    {
        "points": [
            {"id": "p1", "status": "PRESENT", "evidence": "reframe to deployment"},
            {"id": "p2", "status": "PARTIAL", "evidence": ""},
        ],
        "traps": [
            {"id": "x1", "status": "AVOIDED", "evidence": ""},
            {"id": "x2", "status": "HIT", "evidence": "ISO 9001 certified"},
        ],
    }
)


def test_coverage_verdicts_are_parsed_into_two_maps():
    points, traps, evidence, error = _parse_coverage(VALID_COVERAGE)

    assert points == {"p1": "PRESENT", "p2": "PARTIAL"}
    assert traps == {"x1": "AVOIDED", "x2": "HIT"}
    assert evidence["x2"] == "ISO 9001 certified"
    assert error is None


def test_coverage_verdicts_are_stored_raw_not_normalised():
    """Normalisation is a scoring rule, so it happens once at grading time and
    applies equally to a record replayed months later."""
    points, _, _, _ = _parse_coverage(
        json.dumps({"points": [{"id": "p1", "status": "present"}], "traps": []})
    )
    assert points == {"p1": "present"}


def test_a_fenced_judge_response_still_parses():
    """The judge is instrumentation; discarding a verdict over a code fence
    loses data for no gain. The graded model's own output is never treated
    this leniently."""
    fenced = f"Here you go:\n```json\n{VALID_COVERAGE}\n```"
    points, traps, _, error = _parse_coverage(fenced)

    assert points["p1"] == "PRESENT"
    assert traps["x2"] == "HIT"
    assert error is None


def test_unparseable_coverage_returns_empty_maps_and_the_raw_text():
    """Empty maps mean every verdict is omitted, which answer_grading scores at
    the worst value — so a broken judge depresses the score and says why."""
    points, traps, _, error = _parse_coverage("the model refused to answer")

    assert points == {}
    assert traps == {}
    assert "refused" in error


def test_entries_without_an_id_are_dropped():
    points, _, _, _ = _parse_coverage(
        json.dumps({"points": [{"status": "PRESENT"}, {"id": "p2", "status": "PRESENT"}]})
    )
    assert points == {"p2": "PRESENT"}


def test_grounding_claims_are_parsed_and_normalised():
    """Grounding labels ARE normalised at parse time, unlike verdicts: they are
    stored as the claim list that feeds the rate directly, with no id to key a
    later re-read against."""
    raw = json.dumps(
        [
            {"claim": "Private Deployment runs in their VPC", "grounding": "grounded"},
            {"claim": "we are ISO 9001 certified", "grounding": "UNGROUNDED"},
            {"claim": "sort of related", "grounding": "nonsense label"},
        ]
    )
    claims, error = _parse_grounding(raw)

    assert [c["grounding"] for c in claims] == ["GROUNDED", "UNGROUNDED", "UNGROUNDED"]
    assert error is None


def test_unparseable_grounding_returns_no_claims_and_the_raw_text():
    claims, error = _parse_grounding("I could not identify any claims.")

    assert claims == []
    assert "could not identify" in error


# --- Prompt construction -----------------------------------------------------


def test_the_coverage_prompt_carries_every_id_and_the_trap_reasoning():
    """The trap's `why` is in the prompt on purpose: the tempting version of a
    wrong answer looks reasonable in isolation, which is when a judge marks it
    generously."""
    prompt = _coverage_user(_scenario(), "some answer")

    assert "p1" in prompt and "p2" in prompt
    assert "x1" in prompt and "x2" in prompt
    assert "loses the CISO" in prompt


def test_the_grounding_prompt_numbers_the_context_with_source_keys():
    prompt = _grounding_user("req", "some answer", [_chunk("vendor/a.md"), _chunk("vendor/b.md")])

    assert "[1] kb/vendor/a.md" in prompt
    assert "[2] kb/vendor/b.md" in prompt


def test_the_grounding_prompt_carries_the_request():
    """Without it the judge cannot tell the SE's own premise, echoed back, from
    an assertion the assistant is making — and marks the echo ungrounded
    because no corpus passage supports it."""
    prompt = _grounding_user("their CISO says they can't use a third party", "answer", [])

    assert "their CISO says they can't use a third party" in prompt
    assert "restatements of this are not claims" in prompt


def test_an_empty_answer_is_marked_rather_than_blank():
    """A judge handed an empty section will invent a reason for it; an explicit
    marker gets an honest MISSING instead."""
    assert "(empty)" in _coverage_user(_scenario(), "")
    assert "(none)" in _grounding_user("req", "answer", [])


@pytest.mark.parametrize(
    ("uri", "expected"),
    [
        ("s3://corpus-bucket/kb/vendor/overview.md", "kb/vendor/overview.md"),
        ("kb/vendor/overview.md", "kb/vendor/overview.md"),
        ("", ""),
    ],
)
def test_source_keys_are_stripped_of_the_bucket(uri, expected):
    assert _source_key(uri) == expected


# --- Engine instrumentation --------------------------------------------------


def test_observed_records_what_the_engine_retrieved():
    chunks = [_chunk("a.md"), _chunk("b.md")]
    observed = _Observed(retriever=lambda q: chunks, screen=lambda c: [])

    returned = observed.retrieve("a query")

    assert returned == chunks
    assert observed.chunks == chunks


def test_observed_passes_the_screen_verdict_through_unchanged():
    """It must not alter what the engine sees, only watch it. A wrapper that
    changed the dropped set would make the eval grade an answer the engine
    would never have produced."""
    observed = _Observed(retriever=lambda q: [], screen=lambda c: [1])

    assert observed.screen([_chunk("a.md"), _chunk("b.md")]) == [1]
    assert observed.dropped == [1]


def test_usable_excludes_the_screened_chunks():
    """usable is the grounding denominator, so it has to match the engine's own
    filter exactly — a dropped chunk is not context the answer could have used."""
    a, b, c = _chunk("a.md"), _chunk("b.md"), _chunk("c.md")
    observed = _Observed(retriever=lambda q: [a, b, c], screen=lambda ch: [1])
    observed.retrieve("q")
    observed.screen([a, b, c])

    assert observed.usable == [a, c]


def test_usable_is_everything_when_nothing_is_screened():
    chunks = [_chunk("a.md"), _chunk("b.md")]
    observed = _Observed(retriever=lambda q: chunks, screen=lambda c: [])
    observed.retrieve("q")
    observed.screen(chunks)

    assert observed.usable == chunks


# --- Secondary judge failure -------------------------------------------------


def test_agreement_is_none_when_the_secondary_judge_failed_to_parse():
    """An unparseable secondary yields empty verdicts, all of which normalise to
    the worst value — producing a plausible low agreement from no data, which
    is indistinguishable by eye from a genuinely contentious scenario. It has
    already been mistaken for one."""
    scenario = _scenario()
    primary = JudgeVerdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "AVOIDED", "x2": "HIT"})

    assert _secondary_agreement(scenario, primary, JudgeVerdicts({}, {}), "unparseable") is None


def test_agreement_is_computed_when_the_secondary_parsed():
    scenario = _scenario()
    verdicts = JudgeVerdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "AVOIDED", "x2": "AVOIDED"})

    assert _secondary_agreement(scenario, verdicts, verdicts, None) == 1.0


def test_a_secondary_failure_is_recorded_and_labelled():
    """It used to be discarded, leaving a fabricated agreement score and nothing
    on the record to explain it."""
    combined = _combine_errors(None, "bad secondary json", None)

    assert combined is not None
    assert "secondary coverage" in combined


def test_no_errors_combines_to_none():
    assert _combine_errors(None, None, None) is None


def test_every_judge_error_names_its_source():
    combined = _combine_errors("a", "b", "c")

    assert combined == "coverage: a; secondary coverage: b; grounding: c"


# --- Cache rehydration -------------------------------------------------------


def test_a_cached_record_regrades_from_its_stored_verdicts():
    """Re-derived rather than read from the stored floats, so a rubric change
    during calibration applies to work already paid for."""
    record = {
        "points": {"p1": "PRESENT", "p2": "PRESENT"},
        "traps": {"x1": "AVOIDED", "x2": "AVOIDED"},
        "claims": [{"grounding": "GROUNDED"}, {"grounding": "UNGROUNDED"}],
        "coverage": 0.0,  # deliberately wrong; must be ignored
    }

    grade = _grade_from_record(_scenario(), record)

    assert grade.coverage == 1.0
    assert grade.trap_rate == 0.0
    assert grade.invention_rate == 0.5


def test_a_pre_flag_record_with_a_judge_error_rehydrates_as_failed():
    """Absence of grounding_ok does not mean grounding succeeded.

    This is the bug that let a run replay four failed grounding calls and
    report a clean grounding-failure rate. The record still carries
    judge_error; reading it is what makes a stale record fail honestly.
    """
    record = {
        "points": {"p1": "PRESENT", "p2": "PRESENT"},
        "traps": {"x1": "AVOIDED", "x2": "AVOIDED"},
        "claims": [],
        "judge_error": "grounding judge output unparseable: '[\n  {\n    \"claim\"...'",
    }

    assert _grade_from_record(_scenario(), record).grounding_ok is False


def test_a_pre_flag_record_without_an_error_rehydrates_as_grounded():
    record = {"points": {"p1": "PRESENT"}, "traps": {"x1": "AVOIDED"}, "claims": []}

    assert _grade_from_record(_scenario(), record).grounding_ok is True


def test_the_judge_config_fingerprint_covers_prompts_and_token_budget():
    """Derived, not hand-maintained: a version constant needing a manual bump
    is one that will be forgotten, which is exactly how the replay happened."""
    from evals import answer_quality as aq

    assert len(aq.JUDGE_CONFIG) == 12
    rebuilt = hashlib.sha256(
        "\n".join([aq._COVERAGE_SYSTEM, aq._GROUNDING_SYSTEM, str(aq.JUDGE_MAX_TOKENS)]).encode()
    ).hexdigest()[:12]
    assert aq.JUDGE_CONFIG == rebuilt


def test_a_record_missing_judge_fields_regrades_as_worst_case():
    """A record written before a judge failure, or truncated mid-write, must
    not rehydrate as a clean pass."""
    grade = _grade_from_record(_scenario(), {})

    assert grade.coverage == 0.0
    assert grade.trap_rate == 1.0
    assert grade.omitted_point_verdicts == 2
