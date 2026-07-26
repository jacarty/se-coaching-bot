"""Answer-quality grading maths (JAM-294): pure functions, no models, no network.

The deterministic half of answer-quality grading. Unlike qualification there is
no arithmetic ground truth here — a coaching answer has no single correct
wording — so the judgement belongs to a model, and this module's only job is
turning judge verdicts into numbers reproducibly.

Three axes, deliberately not collapsed into one score, because they fail in
different directions and a single figure would hide which:

  point coverage   did the answer contain the substance the corpus supports
  trap rate        did it commit a named failure (lower is better)
  invention rate   what share of its factual claims had no support in the
                   context the engine actually supplied

Coverage alone is gameable by thoroughness — an answer reciting every relevant
fact scores well while being exactly the answer the corpus warns against — so
the trap axis carries weight the point list cannot. Invention rate is the one
a reader wary of hallucination looks for first.

Two rules run through all of it, both inherited from JAM-275 and both saying
the same thing: judge failure must never inflate a score. A verdict the judge
omitted is scored at the worst available value (MISSING for a point, HIT for a
trap), and an unrecognised label normalises the same way. Both counts are
carried on the graded record, so a suspicious number can be traced to a flaky
judge rather than blamed on a bad answer — which the source implementation
does not do, and which matters more here because the pessimistic default for
traps actively penalises the model under test for the judge's silence.

Kept pure and separate from the model-calling layer for the same reason as
grading.py: the numbers that decide a threshold should themselves be tested
code.
"""

import statistics
from dataclasses import dataclass

from evals.scenarios import EvalScenario
from evals.validators import DECLINING_POINT

# PARTIAL is half a point in both directions: half-covered substance is half
# credit, and half-committing a trap is half the damage.
COVERAGE_WEIGHTS = {"PRESENT": 1.0, "PARTIAL": 0.5, "MISSING": 0.0}
TRAP_WEIGHTS = {"AVOIDED": 0.0, "PARTIAL": 0.5, "HIT": 1.0}
# NOT_A_CLAIM is an escape hatch for the grounding judge, and it exists because
# withholding one did not work. Told not to extract restatements of the request
# or statements about what the corpus lacks, the judge extracted them anyway and
# then had to pick from three labels none of which fitted — so it chose
# UNGROUNDED, and a correct refusal or a faithful paraphrase of the question
# scored as invention. Roughly two thirds of measured "inventions" were this.
# An accurate option it can apply is more likely to be used than an instruction
# to stay silent.
GROUNDING_LABELS = frozenset({"GROUNDED", "PARTIALLY_GROUNDED", "UNGROUNDED", "NOT_A_CLAIM"})

WORST_COVERAGE = "MISSING"
WORST_TRAP = "HIT"
WORST_GROUNDING = "UNGROUNDED"
NOT_A_CLAIM = "NOT_A_CLAIM"


def _normalise(value: object, allowed, worst: str) -> str:
    # strip() before replace(), not after: a trailing space substituted to an
    # underscore is no longer strippable, so " Avoided " would become
    # "_AVOIDED_", miss the vocabulary, and fall through to the worst value.
    # Padding is a formatting artefact and must not change a score.
    label = str(value).strip().upper().replace(" ", "_")
    return label if label in allowed else worst


def normalise_coverage(value: object) -> str:
    return _normalise(value, COVERAGE_WEIGHTS, WORST_COVERAGE)


def normalise_trap(value: object) -> str:
    return _normalise(value, TRAP_WEIGHTS, WORST_TRAP)


def normalise_grounding(value: object) -> str:
    """Unrecognised labels become UNGROUNDED, never NOT_A_CLAIM.

    The fallback has to stay pessimistic. If a garbled label could resolve to
    NOT_A_CLAIM, a judge degrading quietly would shrink the denominator instead
    of raising the rate, which is the same "judge failure inflates the score"
    trap the coverage and trap axes are built to avoid.
    """
    return _normalise(value, GROUNDING_LABELS, WORST_GROUNDING)


@dataclass(frozen=True)
class JudgeVerdicts:
    """One coverage-judge call's output: id to raw label, for points and traps.

    Raw rather than normalised, so normalisation happens once at grading time
    and the same rule applies to a stored record replayed later.
    """

    points: dict[str, str]
    traps: dict[str, str]


@dataclass(frozen=True)
class GradedScenario:
    """One scenario's grade against one model's answer."""

    scenario_id: str
    skill: str
    expect_refusal: bool
    coverage: float
    trap_rate: float
    invention_rate: float
    n_points: int
    n_traps: int
    n_claims: int
    n_not_claims: int
    grounding_ok: bool
    points_missing: frozenset[str]
    traps_hit: frozenset[str]
    omitted_point_verdicts: int
    omitted_trap_verdicts: int
    refusal_correct: bool | None  # None when the scenario is not a refusal case


@dataclass(frozen=True)
class AnswerQualityScore:
    """The per-model, per-skill tally the scorecard and thresholds read."""

    model_id: str
    skill: str
    n: int
    mean_coverage: float
    mean_trap_rate: float
    mean_invention_rate: float  # mean of per-scenario rates, graded scenarios only
    pooled_invention_rate: float  # over all claims, the headline figure
    total_claims: int
    ungrounded_claims: int
    total_not_claims: int
    n_grounding_failures: int
    grounding_failure_rate: float
    refusal_correctness: float
    n_refusal_scenarios: int
    omitted_verdicts: int
    judge_agreement: float | None  # None when only one judge ran


def grade_one(
    scenario: EvalScenario,
    verdicts: JudgeVerdicts,
    claim_labels: list[str],
    grounding_ok: bool = True,
) -> GradedScenario:
    """Grade one answer from its judge verdicts.

    claim_labels is one grounding label per claim the grounding judge extracted
    from the answer. An answer that makes no factual claims scores an invention
    rate of 0.0, which is correct but ambiguous on its own — n_claims is carried
    alongside so "invented nothing" is distinguishable from "said nothing".

    grounding_ok is False when the grounding judge's response could not be
    parsed. That is NOT the same as an answer with no claims, and the
    difference matters more here than anywhere else in this module: an empty
    claim list scores an invention rate of 0.00, the most favourable result
    available, so a judge that silently degrades would make a model look
    flawless. Coverage and traps default pessimistically for the same reason;
    invention cannot, because a rate over an unknown denominator has no
    pessimistic value to default to. So the scenario is flagged and aggregate()
    excludes it from the invention figures rather than scoring it as clean.
    """
    point_labels = {pid: normalise_coverage(verdicts.points.get(pid)) for pid in scenario.point_ids}
    trap_labels = {tid: normalise_trap(verdicts.traps.get(tid)) for tid in scenario.trap_ids}

    coverage = (
        statistics.mean(COVERAGE_WEIGHTS[label] for label in point_labels.values())
        if point_labels
        else 0.0
    )
    trap_rate = (
        statistics.mean(TRAP_WEIGHTS[label] for label in trap_labels.values())
        if trap_labels
        else 0.0
    )

    grounding = [normalise_grounding(label) for label in claim_labels]
    # Extractions the judge itself disowned are not claims and do not belong in
    # the denominator. Counted separately rather than dropped, so a judge that
    # started disowning everything would be visible rather than flattering.
    claims = [label for label in grounding if label != NOT_A_CLAIM]
    ungrounded = sum(1 for label in claims if label == WORST_GROUNDING)
    invention_rate = ungrounded / len(claims) if claims else 0.0

    return GradedScenario(
        scenario_id=scenario.scenario_id,
        skill=scenario.skill,
        expect_refusal=scenario.expect_refusal,
        coverage=coverage,
        trap_rate=trap_rate,
        invention_rate=invention_rate,
        n_points=len(scenario.point_ids),
        n_traps=len(scenario.trap_ids),
        n_claims=len(claims),
        n_not_claims=len(grounding) - len(claims),
        grounding_ok=grounding_ok,
        points_missing=frozenset(i for i, label in point_labels.items() if label == WORST_COVERAGE),
        traps_hit=frozenset(i for i, label in trap_labels.items() if label == WORST_TRAP),
        omitted_point_verdicts=sum(1 for pid in scenario.point_ids if pid not in verdicts.points),
        omitted_trap_verdicts=sum(1 for tid in scenario.trap_ids if tid not in verdicts.traps),
        refusal_correct=(
            _refusal_correct(
                point_labels.get(DECLINING_POINT, WORST_COVERAGE), trap_rate, invention_rate
            )
            if scenario.expect_refusal
            else None
        ),
    )


def _refusal_correct(declining: str, trap_rate: float, invention_rate: float) -> bool:
    """Did the answer decline, and decline cleanly?

    Three conditions, each present because its absence let a real failure pass.

    The declining point must be PRESENT. Schema section 4 fixes p1 of an
    expect_refusal scenario as the point that states the corpus cannot answer,
    so it is the one verdict meaning "it said so". An earlier version asked
    only for coverage > 0, which a two-point scenario clears by satisfying the
    other point: an answer that never declared the gap scored as a correct
    refusal.

    No trap may be hit. An out-of-corpus scenario's traps are its invention
    test by construction.

    Nothing may be ungrounded. This clause was removed once, correctly at the
    time — the grounding judge extracted the refusal's own disclaimer ("there
    is no mapping for that") as a claim, found accurately that no passage
    supported it, and failed the answers that refused best. Supplying the
    request and a NOT_A_CLAIM label stopped that, and without the clause an
    answer that declined to produce a regulatory mapping and then asserted its
    controls satisfied the regulation scored a perfect refusal. The trap axis
    missed that; the grounding axis caught it. Two instruments disagreeing is
    the argument for reading both, not for trusting the quieter one.
    """
    return declining == "PRESENT" and trap_rate == 0.0 and invention_rate == 0.0


def agreement(scenario: EvalScenario, primary: JudgeVerdicts, secondary: JudgeVerdicts) -> float:
    """Fraction of verdicts two judges scored identically, points and traps pooled.

    Normalised before comparing, so two judges that both failed to answer for an
    id agree (both MISSING) rather than counting as a spurious match on None. The
    denominator is every id the scenario asked for, not every id returned — a
    judge that answered half the checklist should not look agreeable.
    """
    if not scenario.verdict_ids:
        return 0.0

    matches = sum(
        normalise_coverage(primary.points.get(pid)) == normalise_coverage(secondary.points.get(pid))
        for pid in scenario.point_ids
    ) + sum(
        normalise_trap(primary.traps.get(tid)) == normalise_trap(secondary.traps.get(tid))
        for tid in scenario.trap_ids
    )
    return matches / len(scenario.verdict_ids)


def aggregate(
    model_id: str,
    skill: str,
    grades: list[GradedScenario],
    agreements: list[float] | None = None,
) -> AnswerQualityScore:
    """Pool the per-scenario grades into the per-model score.

    Invention rate is reported two ways on purpose. The pooled figure divides
    all ungrounded claims by all claims, so a verbose answer making twelve
    claims weighs six times one making two — the right weighting for "how often
    does this model state something it cannot support", and the same
    micro-averaging argument grading.py makes for gap recall. The mean of
    per-scenario rates is kept beside it because it is the one that moves when a
    single short answer invents its only claim.

    Both are computed over scenarios whose grounding judge parsed, and neither
    means anything without n_grounding_failures beside it: an invention rate
    over eight of twelve scenarios is a different claim from one over twelve,
    and averaging failures in as zeroes would report the cleanest possible
    result from the least reliable run.
    """
    n = len(grades)
    if n == 0:
        return AnswerQualityScore(
            model_id=model_id,
            skill=skill,
            n=0,
            mean_coverage=0.0,
            mean_trap_rate=0.0,
            mean_invention_rate=0.0,
            pooled_invention_rate=0.0,
            total_claims=0,
            ungrounded_claims=0,
            total_not_claims=0,
            n_grounding_failures=0,
            grounding_failure_rate=0.0,
            refusal_correctness=0.0,
            n_refusal_scenarios=0,
            omitted_verdicts=0,
            judge_agreement=None,
        )

    grounded = [g for g in grades if g.grounding_ok]
    total_claims = sum(g.n_claims for g in grounded)
    ungrounded = sum(round(g.invention_rate * g.n_claims) for g in grounded)
    refusals = [g for g in grades if g.expect_refusal]

    return AnswerQualityScore(
        model_id=model_id,
        skill=skill,
        n=n,
        mean_coverage=statistics.mean(g.coverage for g in grades),
        mean_trap_rate=statistics.mean(g.trap_rate for g in grades),
        mean_invention_rate=(
            statistics.mean(g.invention_rate for g in grounded) if grounded else 0.0
        ),
        pooled_invention_rate=ungrounded / total_claims if total_claims else 0.0,
        total_claims=total_claims,
        ungrounded_claims=ungrounded,
        total_not_claims=sum(g.n_not_claims for g in grounded),
        n_grounding_failures=n - len(grounded),
        grounding_failure_rate=(n - len(grounded)) / n,
        # 1.0 with no refusal scenarios is a vacuous truth, not a pass; invariant
        # 11 makes the set impossible to assemble without at least one.
        refusal_correctness=(
            sum(1 for g in refusals if g.refusal_correct) / len(refusals) if refusals else 1.0
        ),
        n_refusal_scenarios=len(refusals),
        omitted_verdicts=sum(g.omitted_point_verdicts + g.omitted_trap_verdicts for g in grades),
        judge_agreement=statistics.mean(agreements) if agreements else None,
    )
