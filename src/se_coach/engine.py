"""The engine (JAM-62 Phase 1a): what runs after the gateway says yes.

The engine only ever sees a Cleared — the type system enforces "never run
open". It executes the classified skill: for qualify, the rubric goes into
the system channel, the cleared (redacted, screened) text into the user
channel, and the reply is the parsed, formatted qualification. Phase 2 skills
(objection, position, demo_plan) reply honestly that they are not built yet
rather than improvising without their corpus.

The rubric arrives as a string, injected. Loading it from disk is the
caller's job (load_rubric below, reading the copy bundled into the Lambda
package from content/policy/), which keeps every engine function testable
with a two-line fake rubric. The policy/corpus split from content/schema.md
section 5 lands here: the rubric is packaged WITH the code, trusted like the
code, and never retrieved.

A parse failure is Case 1 in miniature: the reply apologises without leaking
the model's raw output into Slack (the raw text is logged for the operator
and tallied by the eval; the user gets an honest sentence, not a stack of
malformed JSON).
"""

import os
from dataclasses import dataclass
from pathlib import Path

from se_coach.gateway.intent import Skill
from se_coach.gateway.pipeline import Cleared
from se_coach.meddpicc import MeddpiccQualification, MeddpiccScore
from se_coach.model import ModelClient
from se_coach.qualify import parse_qualification

_SCORE_MARK = {
    MeddpiccScore.COVERED: "\N{WHITE HEAVY CHECK MARK}",
    MeddpiccScore.PARTIAL: "\N{WARNING SIGN}\ufe0f",
    MeddpiccScore.GAP: "\N{CROSS MARK}",
}

_ELEMENT_LABELS = (
    ("metrics", "Metrics"),
    ("economic_buyer", "Economic Buyer"),
    ("decision_criteria", "Decision Criteria"),
    ("decision_process", "Decision Process"),
    ("paper_process", "Paper Process"),
    ("identified_pain", "Identified Pain"),
    ("champion", "Champion"),
    ("competition", "Competition"),
)

_OUTPUT_INSTRUCTION = """
When you qualify, respond with ONLY a JSON object, no prose, no code fence:
{"metrics": {"score": "...", "finding": "..."},
 "economic_buyer": {"score": "...", "finding": "..."},
 "decision_criteria": {"score": "...", "finding": "..."},
 "decision_process": {"score": "...", "finding": "..."},
 "paper_process": {"score": "...", "finding": "..."},
 "identified_pain": {"score": "...", "finding": "..."},
 "champion": {"score": "...", "finding": "..."},
 "competition": {"score": "...", "finding": "..."}}
Every score is exactly one of: covered, partial, gap. Every finding is one or
two sentences of evidence or absence, per the rubric above."""

_PARSE_FAILURE = (
    "\N{CROSS MARK} I ran the qualification but couldn't form a valid result "
    "from the model's response. This has been logged; please try again."
)

_PHASE_2 = (
    "\N{CONSTRUCTION SIGN} That needs my {label} skill, which isn't built yet "
    "(Phase 2). Today I can qualify a deal against MEDDPICC — paste or "
    "describe the conversation and I'll score it."
)

_SKILL_LABELS = {
    Skill.OBJECTION: "objection-handling",
    Skill.POSITION: "competitive-positioning",
    Skill.DEMO_PLAN: "demo-planning",
}


@dataclass(frozen=True)
class EngineReply:
    """What the worker posts and how it resolves the eyes.

    reaction is a Slack emoji name; the worker swaps 👀 for it on the
    triggering message. Success, failure, and not-built-yet are visually
    distinct at a glance, which is the reaction-as-promise contract paying
    out.
    """

    text: str
    reaction: str


def load_rubric(path: str | None = None) -> str:
    """Read the bundled rubric. Default resolves inside the Lambda package.

    LAMBDA_TASK_ROOT is set by the runtime; locally it falls back to the
    working directory, where content/policy/ serves the same file. The build
    script stages the rubric at policy/meddpicc-rubric.md in the package.
    """
    if path is None:
        root = Path(os.environ.get("LAMBDA_TASK_ROOT", "."))
        candidate = root / "policy" / "meddpicc-rubric.md"
        if not candidate.exists():
            candidate = Path("content") / "policy" / "meddpicc-rubric.md"
        path = str(candidate)
    return Path(path).read_text()


def respond(cleared: Cleared, model: ModelClient, rubric: str) -> EngineReply:
    """Execute the cleared skill. The engine's whole public surface."""
    if cleared.skill is Skill.QUALIFY:
        return _qualify(cleared, model, rubric)
    label = _SKILL_LABELS.get(cleared.skill, cleared.skill.value)
    return EngineReply(text=_PHASE_2.format(label=label), reaction="construction")


def _qualify(cleared: Cleared, model: ModelClient, rubric: str) -> EngineReply:
    # Rubric in system, cleared text in user: the channel split, applied. The
    # user channel carries only what the gateway already redacted and screened.
    system = rubric + "\n" + _OUTPUT_INSTRUCTION
    raw = model.generate(system, cleared.text)

    result = parse_qualification(model.model_id, raw)
    if not result.ok:
        # The raw text is for the log and the eval tally, never for Slack.
        import logging

        logging.getLogger(__name__).warning(
            "qualification parse failed (%s) model=%s raw=%r",
            result.error,
            result.model_id,
            result.raw[:500],
        )
        return EngineReply(text=_PARSE_FAILURE, reaction="x")

    return EngineReply(
        text=format_qualification(result.qualification, result.model_id),
        reaction="white_check_mark",
    )


def format_qualification(qualification: MeddpiccQualification, model_id: str) -> str:
    """Slack mrkdwn: eight verdict lines, then where to focus.

    The focus list is the coaching signal — MEDDPICC is a gap-finding
    framework, so partial/gap elements are surfaced twice: in place, and
    collected at the bottom where a skim-reading SE will actually look.
    """
    lines = ["*MEDDPICC qualification*"]
    focus: list[str] = []

    for field, label in _ELEMENT_LABELS:
        element = getattr(qualification, field)
        lines.append(f"{_SCORE_MARK[element.score]} *{label}* — {element.finding}")
        if element.score is not MeddpiccScore.COVERED:
            focus.append(label)

    if focus:
        lines.append(f"\n*Focus next:* {', '.join(focus)}")
    else:
        lines.append("\nNo gaps found — verify with the rubric, but this deal looks qualified.")

    lines.append(f"_model: {model_id}_")
    return "\n".join(lines)
