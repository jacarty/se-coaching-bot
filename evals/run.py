"""Eval harness entry (JAM-290, extended for JAM-294 and JAM-295).

Two tiers behind one entry point:

  uv run python -m evals.run              offline pre-flight only (CI gate use)
  uv run python -m evals.run --graded     pre-flight, then the model-calling
                                          layers: intent classification,
                                          retrieval precision, qualification
                                          grading, answer quality
  ... --only answer-quality               run one section; comma-separated for
                                          several. Calibration wants this: the
                                          sections are independent, and paying
                                          for classification on every rubric
                                          iteration buys nothing.
  ... --models id1,id2                    Design B: grade several models on
                                          the same transcripts and judge
  ... --skill objection                   which scenario set answer quality runs
  ... --secondary-judge id                second coverage judge, for agreement
  ... --k 10                              retrieval k for the precision section
  ... --fresh                             ignore the checkpoint caches
  ... --keep-cache                        leave the caches in place afterwards
  ... --upload                            also write the scorecard to the
                                          corpus bucket under eval-results/

Long runs are checkpointed per (model, item) as they land, so an interrupted
run resumes rather than restarts, and progress prints per call rather than
going silent for ten minutes.

What the cache key covers is the contract worth knowing, because it decides
when a cached result is still THIS run's result: the graded model, the judges,
a fingerprint of the judge prompts and their token budget, and — for answer
quality — a fingerprint of the scenario set's marking scheme. Change any of
them and the run re-does the work on its own. What the key deliberately does
not cover is the scoring arithmetic, so a change there re-aggregates stored
verdicts for free. That split is the whole design: pay again for a different
question, never for the same question scored differently.

Every graded run writes a scorecard locally, whether or not --upload is set:
a run that produced numbers and kept none of them is a run you have to do
again. The scorecard carries the per-item records — raw excerpts, per-element
truth-vs-prediction, judge verdicts, the answers themselves and every claim
graded ungrounded — because aggregates alone cannot tell you WHY a model
scored what it scored. It also records which sections ran, so a green partial
run is not mistaken later for a green full one.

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
from se_coach.retrieval import RETRIEVAL_K

SECTIONS = ("classification", "retrieval", "qualification", "answer-quality")

# Which cache a section owns. Sections absent from this map hold no state
# between runs, so --fresh has nothing to do for them.
SECTION_CACHES = {
    "qualification": checkpoint.QUALIFICATION_CACHE,
    "answer-quality": checkpoint.ANSWER_QUALITY_CACHE,
}

# Provisional thresholds: collapse detectors, not quality certificates.
#
# Minima. A measured value below the number is a breach.
THRESHOLDS = {
    "schema_conformance": 0.90,
    "gap_recall": 0.60,
    "classification_accuracy": 0.80,
    "retrieval_mean_precision": 0.50,
    "answer_coverage": 0.85,
    "refusal_correctness": 0.50,
    # A property of the rubric rather than of the model. If two independent
    # judges stop agreeing, every other number on this scorecard stops meaning
    # anything, so it is gated for the same reason grounding_failure_rate is.
    # Only applied when a secondary judge actually ran.
    "judge_agreement": 0.70,
}

# Maxima, for the two axes where lower is better. Kept in a separate table
# rather than inverted into "trap avoidance" and "grounding rate", because
# invention rate is the number a reader actually asks for and burying it
# behind its complement to fit the threshold machinery would be a poor trade.
MAX_THRESHOLDS = {
    "answer_trap_rate": 0.20,
    "answer_invention_rate": 0.15,
    # A data-integrity gate rather than a quality one. Invention rate is
    # computed only over scenarios whose grounding judge parsed, so a run with
    # a third of them failed reports a number covering two thirds of the set
    # while looking like a clean pass. This is what stops that being silent.
    "grounding_failure_rate": 0.10,
}

# The answer-quality numbers were set from three runs under the settled rubric
# (coverage 0.92-0.99, trap 0.03-0.07, invention 0.03-0.07, grounding failures
# 0), so they sit close enough to observed behaviour to catch a regression
# rather than only a collapse.
#
# refusal_correctness is the exception and is deliberately left where it is.
# It is currently breached: the model declares the gap in both out-of-corpus
# scenarios and then over-reaches anyway. Lowering the bar to make the run
# green would delete the most useful line on the scorecard. It has passed
# before, so it is a variable signal rather than a light that is always red.

DEFAULT_JUDGE = "global.anthropic.claude-sonnet-4-6"
REGION = "eu-west-1"
RESULTS_DIR = Path("eval-results")


def _sections(arg: str | None) -> list[str]:
    """Parse --only into a section list, in canonical order.

    Order is fixed rather than taken from the argument, so a scorecard's
    "sections" field is comparable between runs however it was typed.
    """
    if not arg:
        return list(SECTIONS)
    chosen = {s.strip() for s in arg.split(",") if s.strip()}
    if unknown := sorted(chosen - set(SECTIONS)):
        raise SystemExit(
            f"unknown section(s): {', '.join(unknown)}. Choose from: {', '.join(SECTIONS)}"
        )
    return [s for s in SECTIONS if s in chosen]


def _parameter(name: str) -> str:
    import boto3

    ssm = boto3.client("ssm", region_name=REGION)
    return ssm.get_parameter(Name=f"/se-coach/{name}")["Parameter"]["Value"]


def _progress(model_id: str, i: int, n: int, item_id: str, status: str) -> None:
    # Short model id: the full inference-profile ids are too long to scan.
    short = model_id.split(".")[-1][:28]
    print(f"    [{i:>2}/{n}] {short:<28} {item_id}  {status}", flush=True)


def _graded(
    sections: list[str],
    models_arg: str | None,
    judge_id: str,
    secondary_judge_id: str | None,
    k: int,
    skill: str,
    resume: bool,
) -> dict:
    from se_coach.model import BedrockModelClient

    primary = _parameter("inference-model-id")
    model_ids = models_arg.split(",") if models_arg else [primary]

    results: dict = {
        "primary_model": primary,
        "judge": judge_id,
        "secondary_judge": secondary_judge_id,
        "skill": skill,
        "sections": sections,
    }

    if "classification" in sections:
        from evals.classification import score_classification

        print(f"\nClassification accuracy ({primary}):", flush=True)
        classification = score_classification(BedrockModelClient(primary, REGION))
        print(
            f"  accuracy {classification.accuracy:.2f} over {classification.n_intented}; "
            f"unclear handling {classification.unclear_handling:.2f} "
            f"over {classification.n_unclear}"
        )
        for expected, got, request in classification.misroutes:
            print(f"  misroute: {expected} -> {got}: {request!r}")
        results["classification"] = dataclasses.asdict(classification)

    if "retrieval" in sections:
        from evals.retrieval_precision import score_retrieval

        print(f"\nRetrieval precision (k={k}):", flush=True)
        retrieval = score_retrieval(_parameter("kb-id"), REGION, k)
        print(f"  mean precision {retrieval.mean_precision:.2f}; top-1 {retrieval.top1_rate:.2f}")
        for q in retrieval.per_query:
            if q.precision < 1.0:
                print(f"  {q.precision:.2f} ({q.relevant}/{q.retrieved}): {q.query!r}")
        results["retrieval"] = dataclasses.asdict(retrieval)

    if "qualification" in sections:
        scores, records = _qualification(model_ids, judge_id, resume)
        results["qualification"] = [dataclasses.asdict(s) for s in scores]
        results["transcripts"] = [dataclasses.asdict(r) for r in records]

    if "answer-quality" in sections:
        scores, records = _answer_quality(
            model_ids, _parameter("kb-id"), judge_id, secondary_judge_id, skill, resume
        )
        results["answer_quality"] = [dataclasses.asdict(s) for s in scores]
        results["scenarios"] = [dataclasses.asdict(r) for r in records]

    return results


def _qualification(model_ids: list[str], judge_id: str, resume: bool) -> tuple[list, list]:
    from evals.qualification import grade_models

    print(f"\nQualification grading (judge: {judge_id}; deltas portable, levels not):", flush=True)
    scores, records = grade_models(
        model_ids, REGION, judge_id=judge_id, resume=resume, on_progress=_progress
    )
    print()
    for score in scores:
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
    return scores, records


def _answer_quality(
    model_ids: list[str],
    kb_id: str,
    judge_id: str,
    secondary_judge_id: str | None,
    skill: str,
    resume: bool,
) -> tuple[list, list]:
    from evals.answer_quality import grade_models as grade_answers

    agreement_note = (
        f"; agreement judge: {secondary_judge_id}" if secondary_judge_id else "; single judge"
    )
    print(f"\nAnswer quality — {skill} (judge: {judge_id}{agreement_note}):", flush=True)

    scores, records = grade_answers(
        model_ids,
        kb_id,
        REGION,
        judge_id=judge_id,
        secondary_judge_id=secondary_judge_id,
        skill=skill,
        resume=resume,
        on_progress=_progress,
    )
    print()
    for score in scores:
        agreement = (
            f"agreement {score.judge_agreement:.2f}"
            if score.judge_agreement is not None
            else "agreement n/a"
        )
        print(
            f"  {score.model_id}: coverage {score.mean_coverage:.2f}, "
            f"trap rate {score.mean_trap_rate:.2f}, "
            f"invention {score.pooled_invention_rate:.2f} "
            f"({score.ungrounded_claims}/{score.total_claims} claims over "
            f"{score.n - score.n_grounding_failures}/{score.n} scenarios; "
            f"{score.total_not_claims} not claims), "
            f"refusal {score.refusal_correctness:.2f} over {score.n_refusal_scenarios}, "
            f"{agreement}"
        )
        if score.n_grounding_failures:
            # Loud, because the invention figure above is over a smaller
            # denominator than the run implies.
            print(
                f"      {score.n_grounding_failures} grounding judge failures — "
                f"invention rate excludes those scenarios"
            )
        if score.omitted_verdicts:
            # The audit trail for the pessimistic defaults. A poor trap rate
            # with a high omission count is a judge problem, not an answer one.
            print(f"      {score.omitted_verdicts} verdicts omitted by the judge")

    _print_answer_failures(records)
    return scores, records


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


def _print_answer_failures(records: list) -> None:
    """The three diagnostics an answer-quality aggregate cannot carry.

    Invented claims are printed in full, verbatim. A pooled invention rate of
    0.08 is a number; "we are ISO 9001 certified" is the thing you act on, and
    it is the single most useful line this harness produces. Traps are printed
    with the scenario so a systematic weakness is visible as a pattern rather
    than as a slightly worse mean. Failed refusals are printed because two
    scenarios is a small denominator and each one deserves reading.
    """
    invented = [(r, c) for r in records for c in r.claims if c.get("grounding") == "UNGROUNDED"]
    if invented:
        print(f"\n  Ungrounded claims ({len(invented)}):")
        for r, claim in invented:
            short = r.model_id.split(".")[-1][:24]
            print(f"    {short:<24} {r.scenario_id}  {claim['claim']!r}")

    hits = [(r, tid) for r in records for tid, status in r.traps.items() if status == "HIT"]
    if hits:
        print(f"\n  Traps hit ({len(hits)}):")
        for r, trap_id in hits:
            short = r.model_id.split(".")[-1][:24]
            print(f"    {short:<24} {r.scenario_id}  {trap_id}")

    failed_refusals = [r for r in records if r.expect_refusal and r.refusal_correct is False]
    if failed_refusals:
        print(f"\n  Failed refusals ({len(failed_refusals)}):")
        for r in failed_refusals:
            short = r.model_id.split(".")[-1][:24]
            answer = r.answer[:200].replace("\n", " ")
            print(f"    {short:<24} {r.scenario_id}  {answer!r}")

    judge_errors = [r for r in records if r.judge_error]
    if judge_errors:
        ids = ", ".join(r.scenario_id for r in judge_errors)
        print(f"\n  Answer-judge parse failures ({len(judge_errors)}): {ids}")


def _apply_thresholds(results: dict) -> list[str]:
    """Threshold the PRIMARY model, on the sections that actually ran.

    Comparison models are measurements, not commitments; a weak comparison
    model failing the run would punish curiosity, so only the primary is
    thresholded. Sections that did not run contribute nothing rather than
    defaulting to zero — a --only run must not fail for what it declined to
    measure, and the scorecard's "sections" field is what stops a green
    partial run reading later as a green full one.
    """
    primary = results["primary_model"]
    minima: dict[str, float] = {}
    maxima: dict[str, float] = {}

    qualification = next(
        (q for q in results.get("qualification") or [] if q["model_id"] == primary), None
    )
    if qualification:
        minima["schema_conformance"] = qualification["schema_conformance"]
        minima["gap_recall"] = qualification["gap_recall"]

    if classification := results.get("classification"):
        minima["classification_accuracy"] = classification["accuracy"]

    if retrieval := results.get("retrieval"):
        minima["retrieval_mean_precision"] = retrieval["mean_precision"]

    answers = next(
        (a for a in results.get("answer_quality") or [] if a["model_id"] == primary), None
    )
    if answers:
        minima["answer_coverage"] = answers["mean_coverage"]
        minima["refusal_correctness"] = answers["refusal_correctness"]
        maxima["answer_trap_rate"] = answers["mean_trap_rate"]
        maxima["answer_invention_rate"] = answers["pooled_invention_rate"]
        maxima["grounding_failure_rate"] = answers["grounding_failure_rate"]
        # Absent on a single-judge run: nothing measured, so nothing to gate.
        if answers.get("judge_agreement") is not None:
            minima["judge_agreement"] = answers["judge_agreement"]

    breaches = [
        f"{name} {value:.2f} below threshold {THRESHOLDS[name]:.2f}"
        for name, value in minima.items()
        if value < THRESHOLDS[name]
    ]
    breaches += [
        f"{name} {value:.2f} above ceiling {MAX_THRESHOLDS[name]:.2f}"
        for name, value in maxima.items()
        if value > MAX_THRESHOLDS[name]
    ]
    return breaches


def _clear_caches(sections: list[str]) -> None:
    """Clear only the caches belonging to sections being run.

    --fresh means "do not resume this run", not "discard everything". Nuking
    the qualification cache while calibrating the answer rubric would throw
    away twenty minutes of unrelated model calls for no reason.
    """
    for section in sections:
        if cache := SECTION_CACHES.get(section):
            checkpoint.clear(cache)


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
    parser.add_argument(
        "--only",
        help=f"comma-separated sections to run; default all. Choices: {', '.join(SECTIONS)}",
    )
    parser.add_argument("--models", help="comma-separated model ids for Design B comparison")
    parser.add_argument("--judge", default=DEFAULT_JUDGE, help="judge model id")
    parser.add_argument(
        "--secondary-judge",
        help="second coverage judge; enables inter-judge agreement on answer quality",
    )
    parser.add_argument(
        "--skill",
        default="objection",
        choices=["objection", "position", "demo_plan"],
        help="which scenario set answer quality runs",
    )
    # Defaults to the width the worker actually retrieves at, so an unflagged
    # run measures precision over the context production sees. It stays a knob
    # because precision@k is a curve worth sampling at other widths; the
    # default is the point on it that describes the live system.
    parser.add_argument(
        "--k",
        type=int,
        default=RETRIEVAL_K,
        help=f"retrieval k for the precision section (default {RETRIEVAL_K}, the live width)",
    )
    parser.add_argument("--fresh", action="store_true", help="ignore the checkpoint caches")
    parser.add_argument(
        "--keep-cache",
        action="store_true",
        help="leave the caches in place after the run (for scoring calibration)",
    )
    parser.add_argument("--upload", action="store_true", help="also write scorecard to S3")
    args = parser.parse_args(argv)

    sections = _sections(args.only)

    print("Eval harness: content-invariant pre-flight.\n")
    if preflight() != 0:
        # Grading against malformed ground truth produces plausible nonsense;
        # hard-stop rather than caveat.
        return 1
    if not args.graded:
        return 0

    if args.fresh:
        _clear_caches(sections)

    results = _graded(
        sections,
        args.models,
        args.judge,
        args.secondary_judge,
        args.k,
        args.skill,
        resume=not args.fresh,
    )
    breaches = _apply_thresholds(results)

    scorecard = {
        "ts": time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime()),
        "thresholds": THRESHOLDS,
        "max_thresholds": MAX_THRESHOLDS,
        "breaches": breaches,
        **results,
    }
    path = _write_local(scorecard)
    print(f"\nscorecard: {path}")
    if args.upload:
        _upload(scorecard)

    # The run completed; the cache has served its purpose and would otherwise
    # make the next run a replay of this one. --keep-cache overrides that for
    # calibration, where re-deriving scores from stored verdicts — without
    # paying for the model calls twice — is the whole reason raw verdicts are
    # stored at all.
    #
    # This used to warn that --keep-cache was the wrong flag after a PROMPT
    # change, because the cached verdicts came from the old prompt. That is no
    # longer true, and the warning had become worse than useless: it argued for
    # a --fresh that costs a full run and buys nothing. The key now covers the
    # judges, their prompts, their token budget and the scenario set (JAM-295),
    # so any of those changing misses on its own and re-runs exactly what it
    # must. The scoring arithmetic is the one thing the key deliberately does
    # not cover, and re-aggregating under new maths is what this flag is for.
    if not args.keep_cache:
        _clear_caches(sections)

    if breaches:
        print("\nTHRESHOLD BREACHES:")
        for b in breaches:
            print(f"  {b}")
        return 1
    print("\nAll thresholds met.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
