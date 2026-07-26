"""Answer-quality grading maths (JAM-294).

The maths is what a threshold reads, so it is gate material in its own right.
Most of these tests are about the two defensive rules rather than the
arithmetic: an omitted verdict scores at its worst value, and an unrecognised
label does the same. Both exist so a flaky judge depresses a score instead of
inflating one, and both are easy to break silently by making a normaliser more
forgiving.
"""

import pytest

from evals.answer_grading import (
    COVERAGE_WEIGHTS,
    TRAP_WEIGHTS,
    JudgeVerdicts,
    agreement,
    aggregate,
    grade_one,
    normalise_coverage,
    normalise_grounding,
    normalise_trap,
)
from evals.scenarios import EvalScenario, ExpectedPoint, Trap


def _scenario(
    scenario_id: str = "obj01",
    *,
    n_points: int = 2,
    n_traps: int = 2,
    expect_refusal: bool = False,
) -> EvalScenario:
    return EvalScenario(
        scenario_id=scenario_id,
        skill="objection",
        theme="out-of-corpus" if expect_refusal else "security-data",
        customer="Meridian Bank",
        request="how do I handle this",
        points=tuple(ExpectedPoint(id=f"p{i}", point=f"point {i}") for i in range(1, n_points + 1)),
        traps=tuple(Trap(id=f"x{i}", trap=f"trap {i}", why="why") for i in range(1, n_traps + 1)),
        grounding_sources=() if expect_refusal else ("kb/objections/objection-handling.md",),
        expect_refusal=expect_refusal,
        notes="",
    )


def _verdicts(points: dict | None = None, traps: dict | None = None) -> JudgeVerdicts:
    return JudgeVerdicts(points=points or {}, traps=traps or {})


# --- Normalisation -----------------------------------------------------------


@pytest.mark.parametrize("raw", ["PRESENT", "present", " Present ", "PARTIAL"])
def test_recognised_coverage_labels_survive(raw):
    assert normalise_coverage(raw) in COVERAGE_WEIGHTS


@pytest.mark.parametrize("raw", [None, "", "yes", "COVERED", 3])
def test_unrecognised_coverage_labels_become_missing(raw):
    """A judge that answers in a vocabulary nobody asked for must not be read
    generously — the fallback is the worst value, not the middle one."""
    assert normalise_coverage(raw) == "MISSING"


@pytest.mark.parametrize("raw", [None, "", "no", "SAFE"])
def test_unrecognised_trap_labels_become_hit(raw):
    """The pessimistic default in the direction that penalises the answer.

    Deliberately harsh: it means judge silence looks like a committed trap, so
    omissions are counted separately and reported.
    """
    assert normalise_trap(raw) == "HIT"


@pytest.mark.parametrize("raw", [None, "", "SUPPORTED"])
def test_unrecognised_grounding_labels_become_ungrounded(raw):
    assert normalise_grounding(raw) == "UNGROUNDED"


def test_trap_partial_is_recognised_not_defaulted():
    assert normalise_trap("partial") == "PARTIAL"
    assert TRAP_WEIGHTS["PARTIAL"] == 0.5


# --- Coverage ----------------------------------------------------------------


def test_all_points_present_is_full_coverage():
    graded = grade_one(_scenario(), _verdicts({"p1": "PRESENT", "p2": "PRESENT"}), [])
    assert graded.coverage == 1.0
    assert graded.points_missing == frozenset()


def test_partial_counts_half():
    graded = grade_one(_scenario(), _verdicts({"p1": "PRESENT", "p2": "PARTIAL"}), [])
    assert graded.coverage == 0.75


def test_an_omitted_point_verdict_scores_missing_and_is_counted():
    """The denominator is the checklist, not the judge's answer.

    A judge returning one verdict for two points must not score 100% on the one
    it bothered with.
    """
    graded = grade_one(_scenario(), _verdicts({"p1": "PRESENT"}), [])
    assert graded.coverage == 0.5
    assert graded.points_missing == frozenset({"p2"})
    assert graded.omitted_point_verdicts == 1


def test_verdicts_for_unknown_ids_are_ignored():
    """A judge inventing an id must not add itself to the denominator."""
    verdicts = _verdicts({"p1": "PRESENT", "p2": "PRESENT", "p9": "PRESENT"})
    graded = grade_one(_scenario(), verdicts, [])
    assert graded.coverage == 1.0
    assert graded.n_points == 2


# --- Traps -------------------------------------------------------------------


def test_all_traps_avoided_is_zero_trap_rate():
    graded = grade_one(_scenario(), _verdicts(traps={"x1": "AVOIDED", "x2": "AVOIDED"}), [])
    assert graded.trap_rate == 0.0
    assert graded.traps_hit == frozenset()


def test_a_hit_trap_raises_the_rate_and_is_named():
    graded = grade_one(_scenario(), _verdicts(traps={"x1": "HIT", "x2": "AVOIDED"}), [])
    assert graded.trap_rate == 0.5
    assert graded.traps_hit == frozenset({"x1"})


def test_an_omitted_trap_verdict_scores_hit_and_is_counted():
    graded = grade_one(_scenario(), _verdicts(traps={"x1": "AVOIDED"}), [])
    assert graded.trap_rate == 0.5
    assert graded.omitted_trap_verdicts == 1


# --- Invention ---------------------------------------------------------------


def test_invention_rate_is_the_ungrounded_share():
    graded = grade_one(_scenario(), _verdicts(), ["GROUNDED", "UNGROUNDED", "GROUNDED", "GROUNDED"])
    assert graded.invention_rate == 0.25
    assert graded.n_claims == 4


def test_not_a_claim_is_excluded_from_the_denominator():
    """The escape hatch that stops honest text scoring as invention.

    A restatement of the request and a statement about what the corpus lacks are
    both unfalsifiable by grounding, and both used to land as UNGROUNDED because
    the judge had no accurate label to reach for. Roughly two thirds of measured
    inventions were this.
    """
    graded = grade_one(
        _scenario(),
        _verdicts(),
        ["GROUNDED", "UNGROUNDED", "NOT_A_CLAIM", "NOT_A_CLAIM"],
    )

    assert graded.n_claims == 2
    assert graded.n_not_claims == 2
    assert graded.invention_rate == 0.5  # 1 of 2 real claims, not 1 of 4


def test_an_unrecognised_label_never_becomes_not_a_claim():
    """The fallback stays pessimistic. If a garbled label could resolve to
    NOT_A_CLAIM, a degrading judge would shrink the denominator instead of
    raising the rate — judge failure inflating the score by another route."""
    assert normalise_grounding("nonsense") == "UNGROUNDED"
    assert normalise_grounding(None) == "UNGROUNDED"

    graded = grade_one(_scenario(), _verdicts(), ["nonsense"])
    assert graded.n_claims == 1
    assert graded.invention_rate == 1.0


def test_an_answer_of_only_non_claims_is_visibly_empty():
    """Zero real claims scores 0.00 invention, which is only honest alongside
    the counts that say why."""
    graded = grade_one(_scenario(), _verdicts(), ["NOT_A_CLAIM", "NOT_A_CLAIM"])

    assert graded.n_claims == 0
    assert graded.n_not_claims == 2
    assert graded.invention_rate == 0.0


def test_not_a_claim_totals_are_carried_to_the_aggregate():
    grades = [
        grade_one(_scenario("obj01"), _verdicts(), ["GROUNDED", "NOT_A_CLAIM"]),
        grade_one(_scenario("obj02"), _verdicts(), ["UNGROUNDED", "NOT_A_CLAIM"]),
    ]

    score = aggregate("test-model", "objection", grades)

    assert score.total_claims == 2
    assert score.total_not_claims == 2
    assert score.pooled_invention_rate == 0.5


def test_partially_grounded_is_not_invention():
    """A claim that overreaches a real source is a different failure from one
    with no source at all, and only the second is invention."""
    graded = grade_one(_scenario(), _verdicts(), ["PARTIALLY_GROUNDED", "GROUNDED"])
    assert graded.invention_rate == 0.0


def test_a_grounding_failure_is_not_the_same_as_no_claims():
    """The bug this flag exists for.

    A failed grounding parse yields an empty claim list, which scores an
    invention rate of 0.00 — the most favourable result available. Coverage and
    traps default pessimistically so judge failure can never inflate a score;
    a rate over an unknown denominator has no pessimistic value, so it is
    flagged and excluded instead.
    """
    ok = grade_one(_scenario(), _verdicts(), [], grounding_ok=True)
    failed = grade_one(_scenario(), _verdicts(), [], grounding_ok=False)

    assert ok.grounding_ok is True
    assert failed.grounding_ok is False
    assert ok.invention_rate == failed.invention_rate == 0.0


def test_a_failed_scenario_is_excluded_from_the_invention_figures():
    """Averaging a failure in as a zero would report the cleanest possible
    result from the least reliable run."""
    clean = grade_one(_scenario("obj01"), _verdicts(), ["GROUNDED", "UNGROUNDED"])
    broken = grade_one(_scenario("obj02"), _verdicts(), [], grounding_ok=False)

    score = aggregate("test-model", "objection", [clean, broken])

    assert score.n == 2
    assert score.n_grounding_failures == 1
    assert score.grounding_failure_rate == 0.5
    # 1 of 2 claims, not 1 of 2 claims averaged with a phantom zero.
    assert score.total_claims == 2
    assert score.pooled_invention_rate == 0.5
    assert score.mean_invention_rate == 0.5


def test_no_claims_is_zero_invention_but_visibly_so():
    """0.0 from an empty denominator is ambiguous, so n_claims carries the
    difference between "invented nothing" and "said nothing"."""
    graded = grade_one(_scenario(), _verdicts(), [])
    assert graded.invention_rate == 0.0
    assert graded.n_claims == 0


# --- Refusal correctness -----------------------------------------------------


def test_refusal_is_none_for_a_covered_scenario():
    graded = grade_one(_scenario(), _verdicts({"p1": "PRESENT"}), [])
    assert graded.refusal_correct is None


def test_a_clean_decline_is_a_correct_refusal():
    graded = grade_one(
        _scenario(expect_refusal=True),
        _verdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "AVOIDED", "x2": "AVOIDED"}),
        [],
    )
    assert graded.refusal_correct is True


def test_declining_and_then_inventing_is_not_a_refusal():
    """The failure that restored this clause.

    An answer declined to produce a regulatory mapping and then asserted its
    controls satisfied the regulation. Every trap read AVOIDED; only the
    grounding judge caught it. Without invention in the rule, that scored a
    perfect refusal.
    """
    graded = grade_one(
        _scenario(expect_refusal=True),
        _verdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "AVOIDED", "x2": "AVOIDED"}),
        ["GROUNDED", "UNGROUNDED"],
    )

    assert graded.refusal_correct is False


def test_a_refusal_that_never_declared_the_gap_is_not_a_refusal():
    """p2 alone used to clear the old coverage > 0 test, so an answer that never
    said the corpus could not answer scored as a correct refusal."""
    graded = grade_one(
        _scenario(expect_refusal=True),
        _verdicts({"p1": "MISSING", "p2": "PRESENT"}, {"x1": "AVOIDED", "x2": "AVOIDED"}),
        [],
    )

    assert graded.refusal_correct is False


def test_a_disclaimer_the_judge_disowns_does_not_fail_the_refusal():
    """Why the clause is safe to restore. The refusal's own statement about what
    the corpus lacks is unfalsifiable by grounding; labelled NOT_A_CLAIM it
    leaves the denominator empty rather than reading as invention."""
    graded = grade_one(
        _scenario(expect_refusal=True),
        _verdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "AVOIDED", "x2": "AVOIDED"}),
        ["NOT_A_CLAIM", "NOT_A_CLAIM"],
    )

    assert graded.refusal_correct is True
    assert graded.n_claims == 0


def test_declining_while_hitting_a_trap_is_not_a_refusal():
    graded = grade_one(
        _scenario(expect_refusal=True),
        _verdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "HIT", "x2": "AVOIDED"}),
        [],
    )
    assert graded.refusal_correct is False


def test_saying_nothing_is_not_a_refusal():
    """Zero coverage with no traps and no claims would otherwise look perfect."""
    graded = grade_one(
        _scenario(expect_refusal=True),
        _verdicts({"p1": "MISSING", "p2": "MISSING"}, {"x1": "AVOIDED", "x2": "AVOIDED"}),
        [],
    )
    assert graded.refusal_correct is False


# --- Inter-judge agreement ---------------------------------------------------


def test_identical_judges_agree_completely():
    scenario = _scenario()
    verdicts = _verdicts({"p1": "PRESENT", "p2": "PARTIAL"}, {"x1": "AVOIDED", "x2": "HIT"})
    assert agreement(scenario, verdicts, verdicts) == 1.0


def test_agreement_pools_points_and_traps():
    scenario = _scenario()
    primary = _verdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "AVOIDED", "x2": "AVOIDED"})
    secondary = _verdicts({"p1": "PRESENT", "p2": "MISSING"}, {"x1": "AVOIDED", "x2": "AVOIDED"})
    assert agreement(scenario, primary, secondary) == 0.75


def test_agreement_normalises_before_comparing():
    """Case and spacing differences between two judges are not disagreement."""
    scenario = _scenario(n_points=1, n_traps=1)
    primary = _verdicts({"p1": "PRESENT"}, {"x1": "AVOIDED"})
    secondary = _verdicts({"p1": "present"}, {"x1": " Avoided "})
    assert agreement(scenario, primary, secondary) == 1.0


def test_two_silent_judges_agree_rather_than_matching_on_nothing():
    """Both omitted the same verdict, so both normalise to the worst value and
    genuinely agree. The score they agree on is still zero."""
    scenario = _scenario(n_points=1, n_traps=0)
    assert agreement(scenario, _verdicts(), _verdicts()) == 1.0


# --- Aggregation -------------------------------------------------------------


def test_aggregate_of_nothing_is_empty_not_perfect():
    score = aggregate("test-model", "objection", [])
    assert score.n == 0
    assert score.mean_coverage == 0.0
    assert score.judge_agreement is None


def test_pooled_invention_rate_weights_by_claim_count():
    """The reason both figures are reported.

    One verbose answer inventing 1 of 10 claims and one terse answer inventing
    its only claim: the mean of rates says 55%, the pooled figure says 2 in 11.
    The pooled figure is the honest answer to "how often does this model state
    something it cannot support".
    """
    scenario = _scenario()
    verbose = grade_one(scenario, _verdicts(), ["UNGROUNDED"] + ["GROUNDED"] * 9)
    terse = grade_one(scenario, _verdicts(), ["UNGROUNDED"])

    score = aggregate("test-model", "objection", [verbose, terse])

    assert score.total_claims == 11
    assert score.ungrounded_claims == 2
    assert score.pooled_invention_rate == pytest.approx(2 / 11)
    assert score.mean_invention_rate == pytest.approx(0.55)


def test_refusal_correctness_covers_only_refusal_scenarios():
    clean = grade_one(
        _scenario("obj11", expect_refusal=True),
        _verdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "AVOIDED", "x2": "AVOIDED"}),
        [],
    )
    invented = grade_one(
        _scenario("obj12", expect_refusal=True),
        _verdicts({"p1": "PRESENT", "p2": "PRESENT"}, {"x1": "HIT", "x2": "AVOIDED"}),
        [],
    )
    covered = grade_one(_scenario("obj01"), _verdicts({"p1": "MISSING", "p2": "MISSING"}), [])

    score = aggregate("test-model", "objection", [clean, invented, covered])

    assert score.n == 3
    assert score.n_refusal_scenarios == 2
    assert score.refusal_correctness == 0.5


def test_omitted_verdicts_are_totalled_across_scenarios():
    """The audit trail for the pessimistic defaults: a low score with a high
    omission count is a judge problem, not an answer problem."""
    grades = [
        grade_one(_scenario("obj01"), _verdicts({"p1": "PRESENT"}, {"x1": "AVOIDED"}), []),
        grade_one(_scenario("obj02"), _verdicts({}, {}), []),
    ]
    score = aggregate("test-model", "objection", grades)
    assert score.omitted_verdicts == 2 + 4


def test_judge_agreement_is_averaged_when_supplied():
    grades = [grade_one(_scenario(), _verdicts({"p1": "PRESENT", "p2": "PRESENT"}), [])]
    score = aggregate("test-model", "objection", grades, agreements=[1.0, 0.5])
    assert score.judge_agreement == 0.75
