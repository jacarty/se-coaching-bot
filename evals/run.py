"""Eval harness entry (JAM-290).

Two tiers behind one entry point:

  uv run python -m evals.run              offline pre-flight only (CI gate use)
  uv run python -m evals.run --graded     pre-flight, then the model-calling
                                          layers: intent classification,
                                          retrieval precision, qualification
                                          grading (deterministic + judge)
  ... --models id1,id2                    Design B: grade several models on
                                          the same transcripts and judge
  ... --fresh                             ignore the checkpoint cache
  ... --upload                            also write the scorecard to the
                                          corpus bucket under eval-results/

Long runs are checkpointed per (model, transcript) as they land, so an
interrupted run resumes rather than restarts, and progress prints per call
rather than going silent for ten minutes.

Every graded run writes a scorecard locally, whether or not --upload is set:
a run that produced numbers and kept none of them is a run you have to do
again. The scorecard carries the per-transcript records — raw excerpts,
per-element truth-vs-prediction, judge verdicts — because aggregates alone
cannot tell you WHY a model scored what it scored.

The pre-flight hard-stops the graded tiers: grading against malformed ground
truth produces numbers that look like results. Thresholds are provisional,
chosen to catch collapse rather than certify excellence, and recorded in
each scorecard so historical results stay interpretable when they change.

The judge caveat rides with every scorecard: judged rates are judge-dependent;
compare under the same judge, trust deltas.
"""

import argparse
import dataclasses
import json
import sys
import time
from pathlib import Path

from evals import checkpoint
from evals.validators import main as preflight

# Provisional thresholds: collapse detectors, not quality certificates.
THRESHOLDS = {
    "schema_conformance": 0.90,
    "gap_recall": 0.60,
    "classification_accuracy": 0.80,
    "retrieval_mean_precision": 0.50,
}

DEFAULT_JUDGE = "global.anthropic.claude-sonnet-4-6"
REGION = "eu-west-1"
RESULTS_DIR = Path("eval-results")


def _parameter(name: str) -> str:
    import boto3

    ssm = boto3.client("ssm", region_name=REGION)
    return ssm.get_parameter(Name=f"/se-coach/{name}")["Parameter"]["Value"]


def _progress(model_id: str, i: int, n: int, transcript_id: str, status: str) -> None:
    # Short model id: the full inference-profile ids are too long to scan.
    short = model_id.split(".")[-1][:28]
    print(f"    [{i:>2}/{n}] {short:<28} {transcript_id}  {status}", flush=True)


def _graded(models_arg: str | None, judge_id: str, k: int, resume: bool) -> dict:
    from evals.classification import score_classification
    from evals.qualification import grade_models
    from evals.retrieval_precision import score_retrieval
    from se_coach.model import BedrockModelClient

    primary = _parameter("inference-model-id")
    model_ids = models_arg.split(",") if models_arg else [primary]

    print(f"\nClassification accuracy ({primary}):", flush=True)
    classification = score_classification(BedrockModelClient(primary, REGION))
    print(
        f"  accuracy {classification.accuracy:.2f} over {classification.n_intented}; "
        f"unclear handling {classification.unclear_handling:.2f} over {classification.n_unclear}"
    )
    for expected, got, request in classification.misroutes:
        print(f"  misroute: {expected} -> {got}: {request!r}")

    print(f"\nRetrieval precision (k={k}):", flush=True)
    retrieval = score_retrieval(_parameter("kb-id"), REGION, k)
    print(f"  mean precision {retrieval.mean_precision:.2f}; top-1 {retrieval.top1_rate:.2f}")
    for q in retrieval.per_query:
        if q.precision < 1.0:
            print(f"  {q.precision:.2f} ({q.relevant}/{q.retrieved}): {q.query!r}")

    print(f"\nQualification grading (judge: {judge_id}; deltas portable, levels not):", flush=True)
    qualification, records = grade_models(
        model_ids, REGION, judge_id=judge_id, resume=resume, on_progress=_progress
    )
    print()
    for score in qualification:
        judged = (
            f"judged {score.judged_gap_identification:.2f}"
            if score.judged_gap_identification is not None
            else "judged n/a"
        )
        print(
            f"  {score.model_id}: conformance {score.schema_conformance:.2f}, "
            f"agreement {score.mean_agreement:.2f}, gap recall {score.gap_recall:.2f} "
            f"(severe {score.severe_gap_recall:.2f}), precision {score.gap_precision:.2f}, "
            f"{judged}"
        )

    _print_repairs(records)
    _print_failures(records)

    return {
        "classification": dataclasses.asdict(classification),
        "retrieval": dataclasses.asdict(retrieval),
        "qualification": [dataclasses.asdict(s) for s in qualification],
        "transcripts": [dataclasses.asdict(r) for r in records],
        "primary_model": primary,
        "judge": judge_id,
    }


def _print_repairs(records: list) -> None:
    """Per-model output tidiness: how often the response needed unwrapping.

    Conformance says a valid qualification was obtained; this says how well
    the model followed "ONLY a JSON object, no prose, no code fence". A model
    at 100% conformance via 100% repair is a different proposition from one
    that never needs touching, and only this line distinguishes them.
    """
    from collections import Counter

    by_model: dict[str, Counter] = {}
    for r in records:
        if r.parsed_ok:
            by_model.setdefault(r.model_id, Counter())[r.repair] += 1
    if not by_model:
        return
    print("\n  Output tidiness (of the responses that parsed):")
    for model_id, counts in by_model.items():
        total = sum(counts.values())
        shape = ", ".join(f"{label} {n}/{total}" for label, n in counts.most_common())
        print(f"    {model_id.split('.')[-1][:28]:<28} {shape}")


def _print_failures(records: list) -> None:
    """Surface parse failures inline: the diagnostic that the aggregate hides.

    One line per failing transcript with the start of what the model actually
    returned. A model failing all 20 the same way is a fixable prompt or
    parse problem; failing 4 different ways is a capability signal. You
    cannot tell those apart from a conformance number.
    """
    failures = [r for r in records if not r.parsed_ok]
    if not failures:
        return
    print(f"\n  Parse failures ({len(failures)}):")
    for r in failures:
        print(f"    {r.model_id.split('.')[-1][:28]:<28} {r.transcript_id}  {r.parse_error}")
        # Head AND tail: a response that fails usually does so at its end
        # (cut off, or trailing prose), which a head-only excerpt never shows.
        head = r.raw_excerpt[:160].replace("\n", " ")
        tail = r.raw_excerpt[-160:].replace("\n", " ")
        print(f"      head: {head!r}")
        if len(r.raw_excerpt) > 320:
            print(f"      tail: {tail!r}")
        print(f"      ({len(r.raw_excerpt)} chars; full text in the scorecard)")

    judge_errors = [r for r in records if r.judge_error]
    if judge_errors:
        ids = ", ".join(r.transcript_id for r in judge_errors)
        print(f"\n  Judge parse failures ({len(judge_errors)}): {ids}")


def _apply_thresholds(results: dict) -> list[str]:
    """Threshold the PRIMARY model only: comparison models are measurements,
    not commitments, and a weak comparison model failing the run would punish
    curiosity."""
    primary = results["primary_model"]
    primary_q = next(q for q in results["qualification"] if q["model_id"] == primary)
    checks = {
        "schema_conformance": primary_q["schema_conformance"],
        "gap_recall": primary_q["gap_recall"],
        "classification_accuracy": results["classification"]["accuracy"],
        "retrieval_mean_precision": results["retrieval"]["mean_precision"],
    }
    return [
        f"{name} {value:.2f} below threshold {THRESHOLDS[name]:.2f}"
        for name, value in checks.items()
        if value < THRESHOLDS[name]
    ]


def _write_local(scorecard: dict) -> Path:
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"{scorecard['ts']}.json"
    path.write_text(json.dumps(scorecard, indent=1, default=str), encoding="utf-8")
    return path


def _upload(scorecard: dict) -> None:
    import boto3

    bucket = _parameter("corpus-bucket")
    key = f"eval-results/{scorecard['ts']}.json"
    boto3.client("s3", region_name=REGION).put_object(
        Bucket=bucket, Key=key, Body=json.dumps(scorecard, indent=1, default=str).encode()
    )
    print(f"uploaded: s3://{bucket}/{key}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SE coach eval harness")
    parser.add_argument("--graded", action="store_true", help="run the model-calling layers")
    parser.add_argument("--models", help="comma-separated model ids for Design B comparison")
    parser.add_argument("--judge", default=DEFAULT_JUDGE, help="judge model id")
    parser.add_argument("--k", type=int, default=6, help="retrieval k")
    parser.add_argument("--fresh", action="store_true", help="ignore the checkpoint cache")
    parser.add_argument("--upload", action="store_true", help="also write scorecard to S3")
    args = parser.parse_args(argv)

    print("Eval harness: content-invariant pre-flight.\n")
    if preflight() != 0:
        # Grading against malformed ground truth produces plausible nonsense;
        # hard-stop rather than caveat.
        return 1
    if not args.graded:
        return 0

    if args.fresh:
        checkpoint.clear()

    results = _graded(args.models, args.judge, args.k, resume=not args.fresh)
    breaches = _apply_thresholds(results)

    scorecard = {
        "ts": time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime()),
        "thresholds": THRESHOLDS,
        "breaches": breaches,
        **results,
    }
    path = _write_local(scorecard)
    print(f"\nscorecard: {path}")
    if args.upload:
        _upload(scorecard)

    # The run completed; the cache has served its purpose and would otherwise
    # make the next run a replay of this one.
    checkpoint.clear()

    if breaches:
        print("\nTHRESHOLD BREACHES:")
        for b in breaches:
            print(f"  {b}")
        return 1
    print("\nAll thresholds met.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
