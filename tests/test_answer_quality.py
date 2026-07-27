"""Answer-quality harness, offline half (JAM-294, extended for JAM-295).

Everything here runs without a model or a network: judge-response parsing, the
engine instrumentation, prompt construction, cache rehydration, and the
fingerprint that decides whether a cached verdict is still this run's verdict.
Those are where the harness can be wrong quietly — a judge verdict silently
dropped looks exactly like a model that missed a point, and the aggregate
cannot tell you which happened.

The model-calling path is not tested here. It is exercised by an actual run,
and a test that faked both the engine and both judges would only assert that
the wiring calls what it calls.
"""

import dataclasses
import hashlib
import json

import pytest

from evals.answer_quality import (
    PROMPT_CONFIG,
    JudgeVerdicts,
    _combine_errors,
    _coverage_user,
    _grade_from_record,
    _grounding_user,
    _Observed,
    _parse_coverage,
    _parse_grounding,
    _scenario_config,
    _secondary_agreement,
    _source_key,
    judge_config,
)
from evals.scenarios import EvalScenario, ExpectedPoint, Trap, load_scenarios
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


def test_a_record_missing_judge_fields_regrades_as_worst_case():
    """A record written before a judge failure, or truncated mid-write, must
    not rehydrate as a clean pass."""
    grade = _grade_from_record(_scenario(), {})

    assert grade.coverage == 0.0
    assert grade.trap_rate == 1.0
    assert grade.omitted_point_verdicts == 2


# --- Fingerprint: the judges (JAM-294) ---------------------------------------


def test_the_prompt_fingerprint_covers_prompts_and_token_budget():
    """Derived, not hand-maintained: a version constant needing a manual bump
    is one that will be forgotten, which is exactly how the replay happened."""
    from evals import answer_quality as aq

    assert len(PROMPT_CONFIG) == 12
    rebuilt = hashlib.sha256(
        "\n".join([aq._COVERAGE_SYSTEM, aq._GROUNDING_SYSTEM, str(aq.JUDGE_MAX_TOKENS)]).encode()
    ).hexdigest()[:12]
    assert rebuilt == PROMPT_CONFIG


# --- Fingerprint: the marking scheme (JAM-295) -------------------------------


def test_the_judge_config_carries_both_halves():
    """The prompts and the checklist they are pointed at. Either changing
    changes what a verdict means, so both are in the key."""
    scenarios = [_scenario()]
    config = judge_config(scenarios)

    assert config.startswith(f"{PROMPT_CONFIG}-")
    assert config.endswith(_scenario_config(scenarios))


def test_the_fingerprint_is_stable_across_calls():
    """Otherwise every run misses its own cache and the resume path is dead
    weight that still costs a full set of model calls."""
    assert judge_config([_scenario()]) == judge_config([_scenario()])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("request", "a materially different request"),
        ("expect_refusal", True),
    ],
)
def test_editing_a_graded_field_changes_the_fingerprint(field, value):
    before = _scenario()
    after = dataclasses.replace(before, **{field: value})

    assert _scenario_config([before]) != _scenario_config([after])


def test_rewriting_a_point_changes_the_fingerprint():
    before = _scenario()
    after = dataclasses.replace(
        before,
        points=(
            ExpectedPoint(id="p1", point="reframes to deployment choice"),
            ExpectedPoint(id="p2", point="names Private Deployment AND the boundary it runs in"),
        ),
    )

    assert _scenario_config([before]) != _scenario_config([after])


def test_rewriting_a_traps_reasoning_changes_the_fingerprint():
    """The `why` goes into the coverage prompt, so it is an input to the
    verdict, not commentary about it."""
    before = _scenario()
    after = dataclasses.replace(
        before,
        traps=(
            before.traps[0],
            Trap(id="x2", trap="invents a certification", why="a rewritten justification"),
        ),
    )

    assert _scenario_config([before]) != _scenario_config([after])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("theme", "a different theme"),
        ("customer", "Ashworth Mutual"),
        ("notes", "rewritten rationale for the next reader"),
        ("grounding_sources", ("kb/vendor/something-else.md",)),
    ],
)
def test_fields_nothing_grades_on_do_not_change_the_fingerprint(field, value):
    """Only what feeds a judge call or an engine call is fingerprinted.

    grounding_sources is the one to watch: it is declared ground truth that
    the grounding judge never sees, because it is handed the RETRIEVED context
    instead. If that ever changes, this test should start failing and the
    hashed field set should change with it.
    """
    before = _scenario()
    after = dataclasses.replace(before, **{field: value})

    assert _scenario_config([before]) == _scenario_config([after])


def test_the_fingerprint_ignores_the_order_scenarios_were_loaded_in():
    """Renaming a file reorders the glob. That must not look like editing a
    rubric and retire a run's worth of judge calls."""
    a = _scenario()
    b = dataclasses.replace(a, scenario_id="obj02")

    assert _scenario_config([a, b]) == _scenario_config([b, a])


def test_editing_one_scenario_retires_the_whole_set():
    """The whole-set decision, asserted rather than assumed.

    An edit to obj02 changes the fingerprint every scenario in the skill is
    keyed under, so the entire set re-runs. That is the accepted cost of the
    simpler rule; the alternative was a per-scenario fingerprint that
    invalidated only what was touched.
    """
    a, b = _scenario(), dataclasses.replace(_scenario(), scenario_id="obj02")
    edited_b = dataclasses.replace(b, request="a materially different request")

    assert _scenario_config([a, b]) != _scenario_config([a, edited_b])


def test_grading_a_subset_is_a_different_fingerprint():
    """Documented consequence rather than a defect: a one-scenario debugging
    run is not the same measurement as the full set, so it neither reads nor
    poisons the full run's cache."""
    a, b = _scenario(), dataclasses.replace(_scenario(), scenario_id="obj02")

    assert _scenario_config([a]) != _scenario_config([a, b])


# --- Fingerprint against real files ------------------------------------------


SCENARIO_FILE = """---
scenario_id: obj01
skill: objection
theme: security-data
customer: Meridian Bank
request: "Their CISO says they can't send data to a third-party service."
expected_points:
  - id: p1
    point: "Reframes to deployment choice."
grounding_sources:
  - kb/objections/objection-handling.md
traps:
  - id: x1
    trap: "Argues zero retention is just as safe."
    why: "Wins the argument and loses the signer."
expect_refusal: false
notes: "Canonical security objection."
---

# Why this scenario

{body}
"""


def _write(directory, body: str, point: str = "Reframes to deployment choice.") -> None:
    text = SCENARIO_FILE.format(body=body).replace("Reframes to deployment choice.", point)
    (directory / "obj01-meridian.md").write_text(text, encoding="utf-8")


def test_rewriting_the_rationale_prose_does_not_change_the_fingerprint(tmp_path):
    """The body is rationale for the next human, not an input to grading.

    Hashing the raw file would make a typo fix here throw away twelve engine
    calls and thirty judge calls, which is the false-miss version of the bug
    this fingerprint exists to fix.
    """
    _write(tmp_path, "The original explanation of why this scenario earns its place.")
    before = _scenario_config(load_scenarios(directory=tmp_path, skill="objection"))

    _write(tmp_path, "A completely rewritten explanation, saying something else entirely.")
    after = _scenario_config(load_scenarios(directory=tmp_path, skill="objection"))

    assert before == after


def test_editing_the_front_matter_on_disk_changes_the_fingerprint(tmp_path):
    """The acceptance criterion, exercised through the real load path."""
    _write(tmp_path, "unchanged rationale")
    before = _scenario_config(load_scenarios(directory=tmp_path, skill="objection"))

    _write(tmp_path, "unchanged rationale", point="Reframes to deployment choice AND names it.")
    after = _scenario_config(load_scenarios(directory=tmp_path, skill="objection"))

    assert before != after
