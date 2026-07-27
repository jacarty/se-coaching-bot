"""Qualification grading (JAM-290): run models against the ground truth.

Design B lives here: the same 20 transcripts, the same production prompt
(engine.build_qualify_system, shared, not reconstructed), run per model, so
schema conformance and gap-detection quality become per-model observables.
The seam is uniform and enforce_schema stays off, so what gets measured is
each model's raw ability to hit the contract — like with like.

Two grading layers, per the JAM-290 split:
  - deterministic (evals/grading.py): score agreement and gap catch-rates,
    pure arithmetic against the front-matter ground truth;
  - LLM-as-judge: for each transcript's KNOWN gaps, did the model's finding
    actually identify the missing evidence?

Every call produces a TranscriptRecord and is checkpointed as it lands. The
record keeps what the aggregate cannot: the raw excerpt on a parse failure,
the per-element truth-vs-prediction grid, and the judge's per-element
verdict. An aggregate says a model scored 0.00 conformance; only the record
says why, and "why" is the whole value of a failing eval.

Judge design note. The judge sees the model's SCORE alongside its finding,
and is told an element scored `covered` cannot count as identified. Without
that, a judge shown only finding text rates "economic buyer is established"
as an identification of a missing economic buyer, which is how a judged rate
pins to 1.00 while deterministic recall sits at 0.83. Judged rates remain
judge-dependent: compare models under the SAME judge and trust deltas, not
levels.

That last sentence is a claim the cache has to hold up (JAM-295). The record
carries the judge's identity and a fingerprint of its prompt, and the cache
keys on both, so switching --judge or editing the prompt re-runs rather than
replaying one judge's verdicts under another's name. Both fields are empty on
an ungraded run, which is what stops such a run silently satisfying a later
graded one.
"""

import hashlib
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field

from evals import checkpoint
from evals.dataset import EvalTranscript, load_transcripts
from evals.grading import ELEMENTS, GradedTranscript, QualificationScore, aggregate, grade_one
from se_coach.engine import build_qualify_system, load_rubric
from se_coach.meddpicc import MeddpiccQualification
from se_coach.model import BedrockModelClient, ModelClient
from se_coach.qualify import parse_qualification

logger = logging.getLogger(__name__)

# How much of a SUCCESSFUL response to keep: enough to eyeball the shape
# without turning the cache into a transcript archive. Failures are kept in
# FULL — a truncated failure excerpt cost three rounds of debugging that a
# complete one would have settled immediately, and failures are rare enough
# that their size does not matter.
RAW_EXCERPT_CHARS = 600

Progress = Callable[[str, int, int, str, str], None]


_JUDGE_SYSTEM = """You are grading a MEDDPICC qualification against known ground truth.
Every element listed below is one where the deal GENUINELY HAS A GAP.
For each, you are shown the score the graded model gave and the finding it wrote.

An element counts as "identified" only if BOTH hold:
  - the model scored it "partial" or "gap" (a score of "covered" is by
    definition a miss, whatever the finding says), AND
  - the finding names the specific missing evidence, rather than asserting
    the element is established or restating it vaguely.

Respond with ONLY a JSON object mapping each element name to "identified" or
"missed". No prose, no code fence."""


# A fingerprint of the one thing that determines what this judge returns for a
# given input: its prompt. It goes on every record and into the cache key, so
# rewording the rubric misses the cache rather than replaying verdicts reached
# under wording that no longer exists.
#
# Derived rather than a hand-maintained version constant, because a constant
# that must be bumped by hand is a constant that will not be. The
# answer-quality layer established both the shape and the reason.
#
# The judge's token budget is deliberately NOT folded in here. This judge runs
# on the seam's default and returns a short object per transcript; unlike the
# answer-quality judges it has no history of truncation, and hashing a value
# this layer never sets would fingerprint something that cannot vary.
JUDGE_CONFIG = hashlib.sha256(_JUDGE_SYSTEM.encode()).hexdigest()[:12]


@dataclass(frozen=True)
class TranscriptRecord:
    """One model's attempt at one transcript, with everything needed to debug it."""

    model_id: str
    transcript_id: str
    parsed_ok: bool
    parse_error: str | None
    raw_excerpt: str
    agreement: float | None
    # The judge is part of the record's identity, not decoration: `judge`
    # below holds its verdicts, and the cache keys on both fields so a judge
    # swap or a prompt edit misses rather than replaying. Empty on an ungraded
    # run, where no judge saw this transcript and no prompt applied.
    judge_model: str = ""
    judge_config: str = ""
    # How much unwrapping the response needed before it validated. "none" is
    # the model doing exactly as instructed; anything else is a presentation
    # habit worth comparing across models.
    repair: str = "none"
    elements: dict[str, dict[str, str]] = field(default_factory=dict)
    caught: list[str] = field(default_factory=list)
    missed: list[str] = field(default_factory=list)
    false_positives: list[str] = field(default_factory=list)
    judge: dict[str, bool] | None = None
    judge_error: str | None = None


def _extract_json(raw: str) -> str:
    """Best-effort JSON extraction from a judge response.

    Applied to the JUDGE's output only, never to the graded model's. The
    graded model's conformance is the measurement; loosening its parse would
    change what conformance means. The judge is instrumentation, and
    instrumentation that discards a verdict over a code fence just loses
    data.
    """
    start, end = raw.find("{"), raw.rfind("}")
    return raw[start : end + 1] if start != -1 and end > start else raw


def _judge_transcript(
    judge: ModelClient,
    transcript: EvalTranscript,
    qualification: MeddpiccQualification,
) -> tuple[dict[str, bool] | None, str | None]:
    """One judge call: element -> did the model identify this known gap."""
    shown = {
        element: {
            "model_score": getattr(qualification, element).score.value,
            "model_finding": getattr(qualification, element).finding,
        }
        for element in sorted(transcript.gap_elements)
    }
    if not shown:
        return {}, None

    raw = judge.generate(_JUDGE_SYSTEM, json.dumps(shown, indent=1)).strip()
    try:
        verdict = json.loads(_extract_json(raw))
        return {e: verdict.get(e) == "identified" for e in shown}, None
    except (json.JSONDecodeError, AttributeError, TypeError):
        logger.warning("judge output unparseable for %s: %r", transcript.transcript_id, raw[:200])
        return None, raw[:RAW_EXCERPT_CHARS]


def _record(
    model_id: str,
    transcript: EvalTranscript,
    raw: str,
    qualification: MeddpiccQualification | None,
    parse_error: str | None,
    grade: GradedTranscript,
    judge_verdict: dict[str, bool] | None,
    judge_error: str | None,
    repair: str = "none",
    judge_model: str = "",
    judge_config: str = "",
) -> TranscriptRecord:
    elements: dict[str, dict[str, str]] = {}
    if qualification is not None:
        for element in ELEMENTS:
            predicted = getattr(qualification, element)
            elements[element] = {
                "truth": transcript.ground_truth[element],
                "predicted": predicted.score.value,
                "finding": predicted.finding,
            }

    return TranscriptRecord(
        model_id=model_id,
        transcript_id=transcript.transcript_id,
        parsed_ok=grade.parsed_ok,
        parse_error=parse_error,
        # Failures keep the WHOLE response; successes keep a readable head.
        # Diagnosing a failure from a truncated excerpt is guesswork, and the
        # guesswork is what this field exists to prevent.
        raw_excerpt=raw if not grade.parsed_ok else raw[:RAW_EXCERPT_CHARS],
        agreement=grade.agreement,
        judge_model=judge_model,
        judge_config=judge_config,
        elements=elements,
        caught=sorted(grade.gt_gaps & grade.predicted_gaps),
        missed=sorted(grade.gt_gaps - grade.predicted_gaps),
        false_positives=sorted(grade.predicted_gaps - grade.gt_gaps),
        judge=judge_verdict,
        judge_error=judge_error,
        repair=repair,
    )


def _grade_from_record(transcript: EvalTranscript, record: dict) -> GradedTranscript:
    """Rebuild the deterministic grade from a cached record, no model call."""
    gt_gaps = transcript.gap_elements
    predicted = frozenset(record["caught"]) | frozenset(record["false_positives"])
    return GradedTranscript(
        transcript_id=transcript.transcript_id,
        parsed_ok=record["parsed_ok"],
        agreement=record["agreement"],
        gt_gaps=gt_gaps,
        predicted_gaps=predicted,
        severe_gaps=transcript.severe_gap_elements,
    )


def grade_model(
    model: ModelClient,
    transcripts: list[EvalTranscript] | None = None,
    judge: ModelClient | None = None,
    rubric: str | None = None,
    cache: dict[str, dict] | None = None,
    on_progress: Progress | None = None,
) -> tuple[QualificationScore, list[TranscriptRecord]]:
    """Run one model over the set; deterministic grades plus optional judge.

    Returns the aggregate AND the per-transcript records, because the
    aggregate alone is what made the first run un-diagnosable.
    """
    transcripts = transcripts if transcripts is not None else load_transcripts()
    system = build_qualify_system(rubric if rubric is not None else load_rubric())
    cache = cache if cache is not None else {}

    # Empty when ungraded, because no judge and no prompt bore on the result.
    # Read once here rather than per transcript, so a record and the key that
    # finds it cannot disagree.
    judge_model = judge.model_id if judge is not None else ""
    judge_config = JUDGE_CONFIG if judge is not None else ""

    grades: list[GradedTranscript] = []
    records: list[TranscriptRecord] = []
    judged_hits = 0
    judged_total = 0
    total = len(transcripts)

    for i, transcript in enumerate(transcripts, start=1):
        cached = cache.get(
            checkpoint.key(model.model_id, judge_model, judge_config, transcript.transcript_id)
        )
        if cached is not None:
            grade = _grade_from_record(transcript, cached)
            grades.append(grade)
            records.append(TranscriptRecord(**cached))
            if cached.get("judge"):
                judged_hits += sum(cached["judge"].values())
                judged_total += len(cached["judge"])
            if on_progress:
                on_progress(model.model_id, i, total, transcript.transcript_id, "cached")
            continue

        raw = model.generate(system, transcript.body)
        result = parse_qualification(model.model_id, raw)
        grade = grade_one(transcript, result.qualification)
        grades.append(grade)

        judge_verdict: dict[str, bool] | None = None
        judge_error: str | None = None
        if judge is not None and result.ok:
            judge_verdict, judge_error = _judge_transcript(judge, transcript, result.qualification)
            if judge_verdict is not None:
                judged_hits += sum(judge_verdict.values())
                judged_total += len(judge_verdict)

        record = _record(
            model.model_id,
            transcript,
            raw,
            result.qualification,
            result.error,
            grade,
            judge_verdict,
            judge_error,
            repair=result.repair.value,
            judge_model=judge_model,
            judge_config=judge_config,
        )
        records.append(record)
        checkpoint.append(record)

        if on_progress:
            if grade.parsed_ok:
                status = "ok" if result.clean else f"ok (repaired: {result.repair.value})"
            else:
                status = f"PARSE FAIL ({result.error})"
            on_progress(model.model_id, i, total, transcript.transcript_id, status)

    judged_rate = (judged_hits / judged_total) if judged_total else None
    return aggregate(model.model_id, grades, judged_gap_identification=judged_rate), records


def grade_models(
    model_ids: list[str],
    region: str,
    judge_id: str | None = None,
    transcripts: list[EvalTranscript] | None = None,
    resume: bool = True,
    on_progress: Progress | None = None,
) -> tuple[list[QualificationScore], list[TranscriptRecord]]:
    """Design B's comparison: same transcripts, same judge, one score per model."""
    transcripts = transcripts if transcripts is not None else load_transcripts()
    rubric = load_rubric()
    judge = BedrockModelClient(judge_id, region) if judge_id else None
    cache = checkpoint.load() if resume else {}

    scores: list[QualificationScore] = []
    records: list[TranscriptRecord] = []
    for model_id in model_ids:
        score, model_records = grade_model(
            BedrockModelClient(model_id, region),
            transcripts,
            judge,
            rubric,
            cache=cache,
            on_progress=on_progress,
        )
        scores.append(score)
        records.extend(model_records)
    return scores, records
