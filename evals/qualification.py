"""Qualification grading (JAM-290): run models against the ground truth.

Design B lives here: the same 20 transcripts, the same production prompt
(engine.build_qualify_system, shared, not reconstructed), run per model, so
schema conformance and gap-detection quality become per-model observables.
The seam is uniform and enforce_schema stays off, so what gets measured is
each model's raw ability to hit the contract — Claude-under-prompt against
Titan-under-prompt, like with like.

Two grading layers, per the JAM-290 split:
  - deterministic (evals/grading.py): score agreement and gap catch-rates,
    pure arithmetic against the front-matter ground truth;
  - LLM-as-judge: for each transcript's KNOWN gaps, did the model's finding
    text actually identify the missing evidence, or merely score the element
    down? One judge call per transcript, structured verdict, judged by a
    fixed judge model.

The judge caveat from rag-eval-framework applies and is carried in the
scorecard: absolute judge rates are judge-dependent and not portable across
judge models; compare models under the SAME judge and trust deltas, not
levels. The deterministic layer has no such dependence.
"""

import json
import logging

from evals.dataset import EvalTranscript, load_transcripts
from evals.grading import GradedTranscript, QualificationScore, aggregate, grade_one
from se_coach.engine import build_qualify_system, load_rubric
from se_coach.model import BedrockModelClient, ModelClient
from se_coach.qualify import parse_qualification

logger = logging.getLogger(__name__)

_JUDGE_SYSTEM = """You are grading a MEDDPICC qualification against known ground truth.
For each listed element, the deal genuinely has a gap, and you are shown the
finding the graded model wrote for that element. Decide whether the finding
IDENTIFIES the actual missing evidence (not merely scores it low).
Respond with ONLY a JSON object mapping each element name to "identified" or
"missed". No prose, no code fence."""


def _judge_transcript(
    judge: ModelClient, transcript: EvalTranscript, findings: dict[str, str]
) -> dict[str, bool] | None:
    """One judge call: element -> did the finding identify the gap.

    Returns None if the judge's own output does not parse — judged rates are
    then computed over the transcripts the judge answered, and the miss is
    logged rather than silently counted either way.
    """
    gaps = {e: findings.get(e, "") for e in sorted(transcript.gap_elements)}
    if not gaps:
        return {}
    user = "Elements with known gaps, and the model's finding for each:\n" + json.dumps(
        gaps, indent=1
    )
    raw = judge.generate(_JUDGE_SYSTEM, user).strip()
    try:
        verdict = json.loads(raw.removeprefix("```json").removeprefix("```").removesuffix("```"))
        return {e: verdict.get(e) == "identified" for e in gaps}
    except (json.JSONDecodeError, AttributeError):
        logger.warning("judge output unparseable for %s: %r", transcript.transcript_id, raw[:200])
        return None


def grade_model(
    model: ModelClient,
    transcripts: list[EvalTranscript] | None = None,
    judge: ModelClient | None = None,
    rubric: str | None = None,
) -> QualificationScore:
    """Run one model over the set; deterministic grades plus optional judge."""
    transcripts = transcripts if transcripts is not None else load_transcripts()
    system = build_qualify_system(rubric if rubric is not None else load_rubric())

    grades: list[GradedTranscript] = []
    judged_hits = 0
    judged_total = 0

    for transcript in transcripts:
        raw = model.generate(system, transcript.body)
        result = parse_qualification(model.model_id, raw)
        grades.append(grade_one(transcript, result.qualification))

        if judge is not None and result.ok:
            findings = {
                e: getattr(result.qualification, e).finding for e in transcript.gap_elements
            }
            verdict = _judge_transcript(judge, transcript, findings)
            if verdict is not None:
                judged_hits += sum(verdict.values())
                judged_total += len(verdict)

    judged_rate = (judged_hits / judged_total) if judged_total else None
    return aggregate(model.model_id, grades, judged_gap_identification=judged_rate)


def grade_models(
    model_ids: list[str],
    region: str,
    judge_id: str | None = None,
    transcripts: list[EvalTranscript] | None = None,
) -> list[QualificationScore]:
    """Design B's comparison: same transcripts, same judge, one score per model."""
    transcripts = transcripts if transcripts is not None else load_transcripts()
    rubric = load_rubric()
    judge = BedrockModelClient(judge_id, region) if judge_id else None
    return [
        grade_model(BedrockModelClient(mid, region), transcripts, judge, rubric)
        for mid in model_ids
    ]
