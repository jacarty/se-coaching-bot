"""Grading maths (JAM-290): pure functions, no models, no network.

The deterministic half of qualification grading. The MEDDPICC verdict is
structured (eight elements, three-value scores), so agreement with ground
truth is arithmetic, not judgement: exact per-element agreement, and the
coaching metric that actually matters — did the model catch the known gaps.
Micro-averaged over pooled elements so a transcript with five gaps weighs
five times one with one, which is the right weighting for "how often does a
real gap get caught".

Kept pure and separate from the model-calling layer so the maths is pytest
gate material: the numbers that decide a threshold should themselves be
tested code.
"""

from dataclasses import dataclass

from evals.dataset import EvalTranscript
from se_coach.meddpicc import MeddpiccQualification, MeddpiccScore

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


@dataclass(frozen=True)
class GradedTranscript:
    """One transcript's grade against one model's output."""

    transcript_id: str
    parsed_ok: bool
    agreement: float | None  # fraction of 8 elements scored identically; None if parse failed
    gt_gaps: frozenset[str]
    predicted_gaps: frozenset[str]
    severe_gaps: frozenset[str]


@dataclass(frozen=True)
class QualificationScore:
    """The per-model tally the scorecard and thresholds read."""

    model_id: str
    n: int
    schema_conformance: float  # parses that met the contract
    mean_agreement: float  # over parsed transcripts only
    gap_recall: float  # pooled: caught gaps / true gaps
    gap_precision: float  # pooled: caught gaps / predicted gaps
    severe_gap_recall: float  # high-severity subset of recall
    judged_gap_identification: float | None  # LLM-judge layer; None if judge skipped


def grade_one(
    transcript: EvalTranscript, prediction: MeddpiccQualification | None
) -> GradedTranscript:
    """Grade one prediction. A failed parse grades as caught-nothing.

    Deliberate: a model that cannot meet the output contract has, for
    coaching purposes, found no gaps — conformance failures should drag the
    quality numbers down, not be quietly excluded from them.
    """
    if prediction is None:
        return GradedTranscript(
            transcript_id=transcript.transcript_id,
            parsed_ok=False,
            agreement=None,
            gt_gaps=transcript.gap_elements,
            predicted_gaps=frozenset(),
            severe_gaps=transcript.severe_gap_elements,
        )

    matches = sum(
        1
        for element in ELEMENTS
        if getattr(prediction, element).score.value == transcript.ground_truth[element]
    )
    predicted = frozenset(
        element
        for element in ELEMENTS
        if getattr(prediction, element).score is not MeddpiccScore.COVERED
    )
    return GradedTranscript(
        transcript_id=transcript.transcript_id,
        parsed_ok=True,
        agreement=matches / len(ELEMENTS),
        gt_gaps=transcript.gap_elements,
        predicted_gaps=predicted,
        severe_gaps=transcript.severe_gap_elements,
    )


def aggregate(
    model_id: str,
    grades: list[GradedTranscript],
    judged_gap_identification: float | None = None,
) -> QualificationScore:
    """Pool the per-transcript grades into the per-model score."""
    n = len(grades)
    parsed = [g for g in grades if g.parsed_ok]

    true_gaps = sum(len(g.gt_gaps) for g in grades)
    caught = sum(len(g.gt_gaps & g.predicted_gaps) for g in grades)
    predicted = sum(len(g.predicted_gaps) for g in grades)
    severe_true = sum(len(g.severe_gaps) for g in grades)
    severe_caught = sum(len(g.severe_gaps & g.predicted_gaps) for g in grades)

    return QualificationScore(
        model_id=model_id,
        n=n,
        schema_conformance=len(parsed) / n if n else 0.0,
        mean_agreement=(sum(g.agreement for g in parsed) / len(parsed)) if parsed else 0.0,
        gap_recall=caught / true_gaps if true_gaps else 1.0,
        gap_precision=caught / predicted if predicted else (1.0 if true_gaps == 0 else 0.0),
        severe_gap_recall=severe_caught / severe_true if severe_true else 1.0,
        judged_gap_identification=judged_gap_identification,
    )
