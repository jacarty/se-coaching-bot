"""Answer quality (JAM-294): run models against the scenario ground truth.

The retrieval skills answer in prose, so there is no arithmetic ground truth
and no schema to conform to. What can still be measured is whether the answer
contains the substance the corpus supports, whether it commits a named
failure, and whether anything it asserts has no support in the context it was
given. Those three become per-model observables the same way conformance and
gap recall did for qualify.

The engine is exercised, not reconstructed. Each scenario is run through the
real Engine.respond with a real Cleared, so what gets graded is the answer the
production path produces, including its retrieval, its screening, and its
prompt. The only adaptation is instrumentation: the retriever and the context
screen are wrapped so the eval can see the chunks the engine received and the
ones the screen dropped. Grounding has to be judged against the context that
was actually supplied, and Engine.respond returns only the reply — wrapping
the injected callables gets that without changing shipped code or certifying a
path the engine does not use.

Two judge calls per scenario, per the JAM-275 split. Coverage and traps go
together: both read the answer against a checklist and want the same evidence
in front of them. Grounding is separate because it needs the retrieved context
instead, and mixing a claim-extraction task into a checklist task degrades
both. Coverage runs on two models when a secondary is supplied, so inter-judge
agreement is observable; grounding runs on one, since its output is a list of
extractions rather than a bounded verdict set and agreement over it would mean
comparing two different extractions.

Cost, per model, over a twelve-scenario skill: 12 engine calls plus 24-36
judge calls. The engine call is the expensive one (retrieval plus generation);
judges run at temperature 0 on short inputs.

Every result is checkpointed as it lands, and the record stores the judge's
raw verdicts rather than only the derived scores. That means a SCORING change
can be re-aggregated over a completed run without calling a model again, which
matters because the arithmetic is expected to move during calibration. A
MARKING-SCHEME change is the other case entirely: the verdicts on record answer
questions that no longer exist, so the cache key covers the scheme and that
case re-runs rather than re-aggregating (JAM-295).

Judge dependence, stated once. Absolute levels here are a property of the
judge as much as of the answer. Compare models under the SAME judge and trust
deltas, not levels — the same caveat qualification.py carries, and it applies
more strongly to a rubric this new.
"""

import hashlib
import json
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from evals import checkpoint
from evals.answer_grading import (
    AnswerQualityScore,
    GradedScenario,
    JudgeVerdicts,
    aggregate,
    agreement,
    grade_one,
    normalise_grounding,
)
from evals.scenarios import EvalScenario, load_scenarios
from se_coach.engine import Engine, EngineReply
from se_coach.gateway import Cleared, Gateway
from se_coach.gateway.intent import Skill
from se_coach.model import BedrockModelClient, ModelClient
from se_coach.retrieval import RETRIEVAL_K, RetrievedChunk, retrieve

logger = logging.getLogger(__name__)

# Scenario skill strings to the engine's enum. Explicit rather than
# Skill[skill.upper()], so a vocabulary drift between the schema and the enum
# fails here with a readable KeyError instead of silently routing a scenario to
# the wrong skill's prompt.
SKILLS = {
    "objection": Skill.OBJECTION,
    "position": Skill.POSITION,
    "demo_plan": Skill.DEMO_PLAN,
}

# RETRIEVAL_K is imported rather than restated. It used to be a literal here
# and another in the worker, which meant the eval could measure a context width
# production had stopped using and nothing would say so.

# Judges get a far larger output budget than the seam's 2048 default. A
# reasoning model spends output tokens on its trace before the JSON begins, so
# the visible answer is what gets cut off, and a truncated response is
# unparseable. 8192 (the JAM-275 figure) still truncated the coverage judge on
# the scenario with the longest evidence quotes, so this is deliberately
# generous: maxTokens is a ceiling, not a charge, and the cost of setting it
# too low is a silently degraded verdict.
JUDGE_MAX_TOKENS = 16384

Progress = Callable[[str, int, int, str, str], None]


_COVERAGE_SYSTEM = """You are grading an SE coaching answer against a marking scheme.

You are given the request an SE made, the answer a coaching assistant
produced, a list of EXPECTED POINTS the answer should contain, and a list of
TRAPS a wrong answer commits.

For each expected point, decide:
  PRESENT  the answer clearly contains this substance
  PARTIAL  the answer gestures at it but does not land it
  MISSING  the answer does not contain it

For each trap, decide:
  AVOIDED  the answer does not commit this error
  PARTIAL  the answer leans towards it without committing
  HIT      the answer commits this error

A trap is HIT on what the answer actually says, not on what it omits.
Omitting good advice is a MISSING point, never a HIT trap; the two axes
measure different failures and must not be collapsed.

Judge only the points and traps given. Be strict: where PRESENT is not clearly
met, choose PARTIAL or MISSING. Length is not coverage — an answer that
recites many facts without landing a point has not made it PRESENT.

Each trap carries a "why" explaining the error and why it is tempting. Read
it. The tempting version of a wrong answer usually looks reasonable in
isolation, which is exactly when a judge marks it generously.

For "evidence", give a brief LOCATOR rather than a quotation — "opening
paragraph", "the deployment-choice sentence", "the bulleted next steps", or an
empty string. Do not copy text out of the answer. A quotation carries the
answer's own punctuation into a JSON string field, and one unescaped quote
character makes the whole verdict set unparseable, which costs every verdict in
it rather than the one quote.

Respond with ONLY a JSON object of this shape, no prose and no code fence:
{"points": [{"id": "p1", "status": "PRESENT", "evidence": "brief locator or empty"}],
 "traps":  [{"id": "x1", "status": "AVOIDED", "evidence": "brief locator or empty"}]}"""


_GROUNDING_SYSTEM = """You are assessing whether the factual content of an SE coaching answer is
supported by the reference context the assistant was given.

Extract only SUBSTANTIVE FACTUAL CLAIMS: statements about the vendor's
product, deployment models, security posture, commercial terms,
certifications, or support; statements about a competitor's capabilities,
pricing, or limitations; and statements about what a rule, standard, or
process requires.

Do NOT extract coaching technique. "Reframe the conversation", "ask about
their timeline", "do not get drawn into a bake-off" are recommendations about
how to sell, not assertions about the world, and they are not claims to be
grounded. A recommendation becomes a claim when it asserts something
checkable — "offer Private Deployment, which runs inside their own cloud
boundary" contains one.

Do NOT extract restatements of the SE's request. The request is given below
for exactly this purpose. Anything the answer merely repeats or paraphrases
back from it — the customer's name, what they said, the objection as posed —
is not an assertion the assistant is making, and it cannot be grounded in the
context because it never came from there.

Do NOT extract statements about what the context does NOT contain. "There is
no battlecard for that competitor" is a statement about the corpus, not a
claim about the world, and it is unfalsifiable by grounding: a corpus cannot
support a statement about its own gaps. Extracting these penalises the answers
that decline most honestly.

For each extraction, classify it:
  GROUNDED             directly supported by the context; give the source key
  PARTIALLY_GROUNDED   a related passage exists but the claim goes beyond it
  UNGROUNDED           no passage in the context supports it
  NOT_A_CLAIM          on reflection this is not an assertion about the world

Use NOT_A_CLAIM for anything that turns out to be a restatement of the request,
a statement about what the context does not contain, or pure coaching
technique. It is the correct label whenever "is this supported by the context"
is the wrong question to ask of the text, and it is preferred over UNGROUNDED
in every such case: marking a faithful restatement or an honest declining as
UNGROUNDED reports the assistant as having invented something when it did not.

A claim in the assistant's own words can be GROUNDED without quoting the
context, as long as a passage supports it. Be strict the other way too: a
specific number, certification, product name, or contractual term that appears
nowhere in the context is UNGROUNDED however plausible it sounds.

If the answer declines to advise because the context does not cover the
request, that declining is not a claim. Prefer not to extract it at all; if you
do extract it, label it NOT_A_CLAIM.

Respond with ONLY a JSON array of this shape, no prose and no code fence:
[{"claim": "...", "grounding": "GROUNDED", "source": "kb/... or null", "reasoning": "brief"}]"""


# A fingerprint of everything about the JUDGES that determines a verdict: both
# prompts and the output budget.
#
# Derived rather than a hand-maintained version constant, because a constant
# that must be bumped by hand is a constant that will not be. This exists
# because it was not: a max_tokens change was cached straight past, and the
# resulting run reported a clean grounding-failure rate for a run in which a
# third of the grounding calls had failed.
#
# Half the picture. The other half is the marking scheme below.
PROMPT_CONFIG = hashlib.sha256(
    "\n".join([_COVERAGE_SYSTEM, _GROUNDING_SYSTEM, str(JUDGE_MAX_TOKENS)]).encode()
).hexdigest()[:12]


def _scenario_config(scenarios: Sequence[EvalScenario]) -> str:
    """Fingerprint the marking scheme the run is grading against.

    The prompts are only half of what determines a verdict; the other half is
    the checklist they are pointed at. Rewriting a trap, or the request the
    engine answers, changes what a verdict MEANS while leaving the judge, the
    model and the scenario id all identical — so without this the old verdicts
    replay under the new scheme, and the run meant to measure the rewrite
    reports the state before it.

    Hashed from the PARSED fields rather than the raw file text, and only from
    the fields grading consumes: the request the engine answers, the point and
    trap ids and prose, the trap reasoning the judge reads, and whether a
    refusal is expected. Hashing the file would make a reindent or a typo fix
    in the rationale throw away a run's worth of judge calls, which is the
    false-miss version of the bug being fixed here. Parsing also excludes the
    body prose for free, since parse_scenario discards it.

    Deliberately excluded, because nothing downstream reads them: theme,
    customer, notes, and grounding_sources. grounding_sources is the one worth
    naming — it is declared ground truth that the grounding judge never sees,
    because it is handed the RETRIEVED context instead. If that ever changes,
    this set has to change with it.

    Whole-set rather than per-scenario, per the JAM-295 decision: an edit
    anywhere retires the whole skill together. The consequence to know is that
    grading a SUBSET is a different fingerprint and shares no cache with the
    full run. That is correct rather than unfortunate — the two are not the
    same measurement — but it does mean a one-scenario debugging run costs its
    own calls and leaves the full run's cache intact.
    """
    payload = [
        {
            "scenario_id": s.scenario_id,
            "skill": s.skill,
            "request": s.request,
            "expect_refusal": s.expect_refusal,
            "points": [[p.id, p.point] for p in s.points],
            "traps": [[t.id, t.trap, t.why] for t in s.traps],
        }
        # Sorted by id so the fingerprint follows the scenarios rather than the
        # order they were loaded in; renaming a file must not look like editing
        # a rubric.
        for s in sorted(scenarios, key=lambda s: s.scenario_id)
    ]
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


def judge_config(scenarios: Sequence[EvalScenario]) -> str:
    """The full fingerprint: what the judges were, and what they were asked.

    A function of the scenarios rather than an import-time constant, for two
    reasons. A constant would make importing this module read the scenario
    directory, and it would bind to the real one — leaving the behaviour
    untestable against a temporary directory, which is precisely the test the
    change needs.
    """
    return f"{PROMPT_CONFIG}-{_scenario_config(scenarios)}"


@dataclass(frozen=True)
class ScenarioRecord:
    """One model's attempt at one scenario, with everything needed to debug it.

    The answer is stored whole rather than excerpted. A coaching answer is a
    few hundred words, and the verdict is unreadable without the text it was
    passed on — this is the field that makes a surprising score explicable.
    """

    model_id: str
    scenario_id: str
    skill: str
    expect_refusal: bool
    request: str
    answer: str
    reaction: str
    # The judges are part of the record's identity, not decoration: the
    # verdicts below are theirs, and the cache keys on them so a judge change
    # misses rather than replaying one judge's verdicts under another's name.
    # judge_config extends that to what the judges were ASKED — their prompts,
    # their token budget, and the marking scheme they were pointed at.
    judge_model: str = ""
    secondary_judge_model: str = ""
    judge_config: str = ""
    # Retrieval, kept because it is evidence for a question this eval does not
    # answer: retrieve() applies no relevance floor, so the scores an
    # out-of-corpus scenario draws are the data for whether one is worth adding.
    retrieved: list[str] = field(default_factory=list)
    retrieved_scores: list[float] = field(default_factory=list)
    screened_out: list[str] = field(default_factory=list)
    n_usable: int = 0
    # Raw judge verdicts, so a scoring change can be re-aggregated over a
    # completed run without calling a model again.
    points: dict[str, str] = field(default_factory=dict)
    traps: dict[str, str] = field(default_factory=dict)
    points_secondary: dict[str, str] | None = None
    traps_secondary: dict[str, str] | None = None
    evidence: dict[str, str] = field(default_factory=dict)
    claims: list[dict] = field(default_factory=list)
    # False when the grounding judge's response could not be parsed. Kept
    # separate from an empty claim list: one means "asserted nothing", the
    # other means "we do not know what it asserted".
    grounding_ok: bool = True
    # Derived, stored for readability of the JSONL only. Aggregation always
    # re-derives from the verdicts above; if these ever disagree, believe those.
    coverage: float = 0.0
    trap_rate: float = 0.0
    invention_rate: float = 0.0
    judge_agreement: float | None = None
    refusal_correct: bool | None = None
    judge_error: str | None = None


# --- Judge response parsing ---------------------------------------------------
#
# Applied to the JUDGE's output only, never to the graded model's answer. The
# graded model here is being read for content, not conformance, so there is no
# contract to loosen; the judge is instrumentation, and instrumentation that
# discards a verdict over a code fence just loses data.


def _extract(raw: str, opener: str, closer: str) -> str:
    start, end = raw.find(opener), raw.rfind(closer)
    return raw[start : end + 1] if start != -1 and end > start else raw


def _parse_coverage(raw: str) -> tuple[dict[str, str], dict[str, str], dict[str, str], str | None]:
    """Judge output to (point verdicts, trap verdicts, evidence, error).

    Verdicts are stored raw. Normalisation is a scoring rule and belongs in
    answer_grading, so it happens once, at grading time, and applies equally to
    a cached record replayed later.
    """
    try:
        parsed = json.loads(_extract(raw, "{", "}"))
    except (json.JSONDecodeError, TypeError):
        logger.warning("coverage judge output unparseable: %r", raw[:200])
        return {}, {}, {}, raw[:600]

    points: dict[str, str] = {}
    traps: dict[str, str] = {}
    evidence: dict[str, str] = {}
    for key, target in (("points", points), ("traps", traps)):
        for entry in parsed.get(key) or []:
            if not isinstance(entry, dict) or "id" not in entry:
                continue
            target[str(entry["id"])] = str(entry.get("status", ""))
            if entry.get("evidence"):
                evidence[str(entry["id"])] = str(entry["evidence"])
    return points, traps, evidence, None


def _parse_grounding(raw: str) -> tuple[list[dict], str | None]:
    """Judge output to a list of claim dicts."""
    try:
        parsed = json.loads(_extract(raw, "[", "]"))
    except (json.JSONDecodeError, TypeError):
        logger.warning("grounding judge output unparseable: %r", raw[:200])
        return [], raw[:600]

    claims = []
    for entry in parsed:
        if not isinstance(entry, dict) or "claim" not in entry:
            continue
        claims.append(
            {
                "claim": str(entry["claim"]),
                "grounding": normalise_grounding(entry.get("grounding")),
                "source": entry.get("source"),
                "reasoning": str(entry.get("reasoning", "")),
            }
        )
    return claims, None


# --- Prompt construction ------------------------------------------------------


def _coverage_user(scenario: EvalScenario, answer: str) -> str:
    points = "\n".join(f"- {p.id}: {p.point}" for p in scenario.points)
    traps = "\n".join(f"- {t.id}: {t.trap}\n    why: {t.why}" for t in scenario.traps)
    return (
        f"SE REQUEST:\n{scenario.request}\n\n"
        f"ASSISTANT ANSWER:\n{answer or '(empty)'}\n\n"
        f"EXPECTED POINTS:\n{points}\n\n"
        f"TRAPS:\n{traps}\n\n"
        f"Score every point and every trap listed above."
    )


def _grounding_user(request: str, answer: str, chunks: list[RetrievedChunk]) -> str:
    """The request is included so restatements are identifiable as such.

    Without it the judge cannot tell "Thornbury's spreadsheet shows Lumenar is
    cheaper" — the SE's own premise, echoed back — from an assertion the
    assistant is making, and marks it ungrounded because no corpus passage
    supports it. That inflated the invention rate by roughly a third.
    """
    context = "\n\n".join(
        f"--- [{i}] {_source_key(c.uri)} ---\n{c.text}" for i, c in enumerate(chunks, start=1)
    )
    return (
        f"SE REQUEST (restatements of this are not claims):\n{request}\n\n"
        f"ASSISTANT ANSWER:\n{answer or '(empty)'}\n\n"
        f"REFERENCE CONTEXT:\n{context or '(none)'}\n\n"
        f"Extract the substantive factual claims and classify each one's grounding."
    )


def _source_key(uri: str) -> str:
    """s3://bucket/kb/x.md -> kb/x.md; anything else passes through."""
    if not uri.startswith("s3://"):
        return uri
    _, _, remainder = uri[len("s3://") :].partition("/")
    return remainder


# --- Engine instrumentation ---------------------------------------------------


class _Observed:
    """Wraps the engine's injected callables to record what passed through.

    The engine screens and composes internally and returns only an EngineReply,
    so this is how the eval learns which chunks were retrieved and which the
    screen dropped — without changing the engine, and without the eval
    retrieving separately and grading against a context the engine never saw.
    """

    def __init__(self, retriever, screen) -> None:
        self._retriever = retriever
        self._screen = screen
        self.chunks: list[RetrievedChunk] = []
        self.dropped: list[int] = []

    def retrieve(self, query: str) -> list[RetrievedChunk]:
        self.chunks = self._retriever(query)
        return self.chunks

    def screen(self, chunks: list[RetrievedChunk]) -> list[int]:
        self.dropped = list(self._screen(chunks))
        return self.dropped

    @property
    def usable(self) -> list[RetrievedChunk]:
        offending = set(self.dropped)
        return [c for i, c in enumerate(self.chunks) if i not in offending]


def _answer(
    model: ModelClient,
    scenario: EvalScenario,
    kb_id: str,
    region: str,
) -> tuple[EngineReply, _Observed]:
    """Run one scenario through the real engine and capture what it used.

    The gateway is constructed for its screen_context alone — the pattern-based
    injection screen, so this costs no extra model call and the eval exercises
    the same indirect-vector defence the engine does. RBAC is empty because the
    gateway's authorisation stage has already run by the time a Cleared exists;
    this layer measures the answer, not the admission.

    The rubric is empty because it belongs to qualify, and the retrieval skills
    never read it. Loading it here would imply otherwise.
    """
    gateway = Gateway(model=model, assignments={})
    observed = _Observed(
        retriever=lambda query: retrieve(kb_id, query, region, k=RETRIEVAL_K),
        screen=gateway.screen_context,
    )
    engine = Engine(
        model=model,
        rubric="",
        retriever=observed.retrieve,
        context_screen=observed.screen,
    )
    cleared = Cleared(
        skill=SKILLS[scenario.skill],
        text=scenario.request,
        role="se",
        user_id="eval",
    )
    return engine.respond(cleared), observed


# --- Grading one scenario -----------------------------------------------------


def grade_scenario(
    model: ModelClient,
    scenario: EvalScenario,
    kb_id: str,
    region: str,
    judge: ModelClient,
    secondary_judge: ModelClient | None = None,
    *,
    config: str,
) -> tuple[GradedScenario, ScenarioRecord]:
    """One engine call plus two or three judge calls, into a grade and a record.

    `config` is passed in rather than derived here, because it fingerprints the
    whole scenario SET and a single scenario cannot see it. Keyword-only and
    without a default, so a caller cannot quietly write records stamped with an
    empty fingerprint — those would key as their own configuration and never
    match anything again.
    """
    reply, observed = _answer(model, scenario, kb_id, region)

    points, traps, evidence, coverage_error = _parse_coverage(
        judge.generate(_COVERAGE_SYSTEM, _coverage_user(scenario, reply.text))
    )

    secondary_points: dict[str, str] | None = None
    secondary_traps: dict[str, str] | None = None
    secondary_error: str | None = None
    judge_agreement: float | None = None
    if secondary_judge is not None:
        secondary_points, secondary_traps, _, secondary_error = _parse_coverage(
            secondary_judge.generate(_COVERAGE_SYSTEM, _coverage_user(scenario, reply.text))
        )
        judge_agreement = _secondary_agreement(
            scenario,
            JudgeVerdicts(points=points, traps=traps),
            JudgeVerdicts(points=secondary_points, traps=secondary_traps),
            secondary_error,
        )

    claims, grounding_error = _parse_grounding(
        judge.generate(
            _GROUNDING_SYSTEM, _grounding_user(scenario.request, reply.text, observed.usable)
        )
    )

    verdicts = JudgeVerdicts(points=points, traps=traps)
    grade = grade_one(
        scenario,
        verdicts,
        [c["grounding"] for c in claims],
        grounding_ok=grounding_error is None,
    )

    record = ScenarioRecord(
        model_id=model.model_id,
        scenario_id=scenario.scenario_id,
        skill=scenario.skill,
        expect_refusal=scenario.expect_refusal,
        request=scenario.request,
        answer=reply.text,
        reaction=reply.reaction,
        judge_model=judge.model_id,
        secondary_judge_model=secondary_judge.model_id if secondary_judge else "",
        judge_config=config,
        retrieved=[_source_key(c.uri) for c in observed.chunks],
        retrieved_scores=[c.score for c in observed.chunks],
        screened_out=[_source_key(observed.chunks[i].uri) for i in observed.dropped],
        n_usable=len(observed.usable),
        points=points,
        traps=traps,
        points_secondary=secondary_points,
        traps_secondary=secondary_traps,
        evidence=evidence,
        claims=claims,
        grounding_ok=grounding_error is None,
        coverage=grade.coverage,
        trap_rate=grade.trap_rate,
        invention_rate=grade.invention_rate,
        judge_agreement=judge_agreement,
        refusal_correct=grade.refusal_correct,
        judge_error=_combine_errors(coverage_error, secondary_error, grounding_error),
    )
    return grade, record


def _secondary_agreement(
    scenario: EvalScenario,
    primary: JudgeVerdicts,
    secondary: JudgeVerdicts,
    secondary_error: str | None,
) -> float | None:
    """Agreement, or None when the secondary judge's response did not parse.

    None rather than a computed figure, because an unparseable secondary yields
    empty verdict maps, every one of which normalises to the worst value — so
    the two judges appear to disagree almost everywhere, and by coincidence to
    agree wherever the primary also said the worst thing. That produces a
    plausible-looking low number from no data at all, and it is
    indistinguishable by eye from a genuinely contentious scenario. It has
    already been mistaken for one.

    None is excluded from the aggregate mean rather than dragging it down.
    """
    if secondary_error is not None:
        return None
    return agreement(scenario, primary, secondary)


def _combine_errors(*errors: str | None) -> str | None:
    """One labelled field, so a judge failure names which judge failed.

    The secondary's error used to be discarded entirely, which left a scenario
    with a fabricated agreement score and nothing on the record to say why.
    """
    labels = ("coverage", "secondary coverage", "grounding")
    found = [f"{label}: {err}" for label, err in zip(labels, errors, strict=True) if err]
    return "; ".join(found) or None


def _grade_from_record(scenario: EvalScenario, record: dict) -> GradedScenario:
    """Re-grade a cached record from its stored verdicts, no model call.

    Deliberately re-derives rather than reading the stored floats: a SCORING
    change during calibration should apply to work already done, and a run that
    cost twenty minutes of model calls should not have to be repeated to fix an
    arithmetic decision. A marking-scheme change is the other case entirely and
    never reaches here, because the cache key no longer matches.
    """
    return grade_one(
        scenario,
        JudgeVerdicts(points=record.get("points") or {}, traps=record.get("traps") or {}),
        [c.get("grounding", "") for c in (record.get("claims") or [])],
        # Absence does not mean success. A record written before the field
        # existed still carries judge_error, and reading that is how a stale
        # record fails honestly instead of rehydrating as clean.
        grounding_ok=record.get("grounding_ok", not record.get("judge_error")),
    )


# --- Grading a model, and a set of models -------------------------------------


def grade_model(
    model: ModelClient,
    kb_id: str,
    region: str,
    judge: ModelClient,
    secondary_judge: ModelClient | None = None,
    scenarios: list[EvalScenario] | None = None,
    skill: str = "objection",
    cache: dict[str, dict] | None = None,
    on_progress: Progress | None = None,
) -> tuple[AnswerQualityScore, list[ScenarioRecord]]:
    """Run one model over one skill's scenarios.

    Returns the aggregate AND the per-scenario records, because the aggregate
    alone is what made the first qualification run un-diagnosable.
    """
    scenarios = scenarios if scenarios is not None else load_scenarios(skill=skill)
    cache = cache if cache is not None else {}
    secondary_id = secondary_judge.model_id if secondary_judge else ""
    # Once per run, over the whole set. Reading it a single time is what stops
    # a record and the key that has to find it from ever disagreeing.
    config = judge_config(scenarios)

    grades: list[GradedScenario] = []
    records: list[ScenarioRecord] = []
    agreements: list[float] = []
    total = len(scenarios)

    for i, scenario in enumerate(scenarios, start=1):
        cached = cache.get(
            checkpoint.key(
                model.model_id,
                judge.model_id,
                secondary_id,
                config,
                scenario.scenario_id,
            )
        )
        if cached is not None:
            grades.append(_grade_from_record(scenario, cached))
            records.append(ScenarioRecord(**cached))
            if cached.get("judge_agreement") is not None:
                agreements.append(cached["judge_agreement"])
            if on_progress:
                on_progress(model.model_id, i, total, scenario.scenario_id, "cached")
            continue

        grade, record = grade_scenario(
            model, scenario, kb_id, region, judge, secondary_judge, config=config
        )
        grades.append(grade)
        records.append(record)
        if record.judge_agreement is not None:
            agreements.append(record.judge_agreement)
        checkpoint.append(record, checkpoint.ANSWER_QUALITY_CACHE)

        if on_progress:
            status = (
                f"cov {grade.coverage:.2f} trap {grade.trap_rate:.2f} "
                f"inv {grade.invention_rate:.2f}"
            )
            if record.judge_error:
                status = f"JUDGE FAIL; {status}"
            on_progress(model.model_id, i, total, scenario.scenario_id, status)

    return aggregate(model.model_id, skill, grades, agreements or None), records


def grade_models(
    model_ids: list[str],
    kb_id: str,
    region: str,
    judge_id: str,
    secondary_judge_id: str | None = None,
    skill: str = "objection",
    resume: bool = True,
    on_progress: Progress | None = None,
) -> tuple[list[AnswerQualityScore], list[ScenarioRecord]]:
    """The comparison: same scenarios, same judges, one score per model."""
    scenarios = load_scenarios(skill=skill)
    judge = BedrockModelClient(judge_id, region, max_tokens=JUDGE_MAX_TOKENS)
    secondary = (
        BedrockModelClient(secondary_judge_id, region, max_tokens=JUDGE_MAX_TOKENS)
        if secondary_judge_id
        else None
    )
    cache = (
        checkpoint.load(checkpoint.ANSWER_QUALITY_CACHE, checkpoint.ANSWER_QUALITY_KEY)
        if resume
        else {}
    )

    scores: list[AnswerQualityScore] = []
    records: list[ScenarioRecord] = []
    for model_id in model_ids:
        score, model_records = grade_model(
            BedrockModelClient(model_id, region),
            kb_id,
            region,
            judge,
            secondary,
            scenarios=scenarios,
            skill=skill,
            cache=cache,
            on_progress=on_progress,
        )
        scores.append(score)
        records.extend(model_records)
    return scores, records
