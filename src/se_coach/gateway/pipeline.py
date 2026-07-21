"""The gateway pipeline (JAM-289): the fixed walk every request takes.

    redact -> injection screen -> classify intent -> RBAC -> cleared

The order is load-bearing and the tests assert it structurally:

  - redaction first, so nothing downstream (screen snippets, audit events,
    the classifier, the engine, the reply) ever holds raw PII;
  - the screen before the classifier, because the classifier IS a model call
    and the whole point of screening is that unscreened text never reaches
    any model;
  - classification before RBAC, because "may this role use this skill" is
    unanswerable until the skill is known;
  - audit at every stage, terminal ones included, so the trail exists for
    rejections as well as clearances.

The gateway returns a verdict; it does not execute. Cleared hands the engine
a skill and screened text; Rejected carries a user-facing message the worker
can post as-is. The engine never sees a request the gateway did not clear,
which is the "never run open" property JAM-62 names.
"""

from dataclasses import dataclass

from se_coach.gateway.audit import Auditor
from se_coach.gateway.injection import screen
from se_coach.gateway.intent import Skill, classify
from se_coach.gateway.rbac import decide, resolve_role
from se_coach.gateway.redact import PatternRedactor, Redactor
from se_coach.model import ModelClient

_CLARIFY = (
    "I'm not sure which kind of help you're after. I can qualify a deal "
    "against MEDDPICC, help handle an objection, work on competitive "
    "positioning, or plan a demo — could you rephrase with a bit more detail?"
)
_BLOCKED = "I can't process that request."
_DENIED = "You're not authorised to use that capability."


@dataclass(frozen=True)
class Command:
    """What the worker hands the gateway: who said what, and where."""

    user_id: str
    text: str
    channel: str = ""
    ts: str = ""


@dataclass(frozen=True)
class Cleared:
    """A request the engine may act on: the skill, and only screened text."""

    skill: Skill
    text: str
    role: str
    user_id: str


@dataclass(frozen=True)
class Rejected:
    """A request the engine must never see. user_message is postable as-is."""

    stage: str
    reason: str
    user_message: str


class Gateway:
    """The seam JAM-62 defined, now filled.

    Construction-time injection throughout: the model (so the classifier is
    fakeable), the assignments (so tests never touch SSM), the auditor (so
    tests can read the trail), the redactor (so Presidio can slot in). The
    worker builds one real Gateway per invocation from SSM-sourced parts.
    """

    def __init__(
        self,
        model: ModelClient,
        assignments: dict[str, str],
        auditor: Auditor | None = None,
        redactor: Redactor | None = None,
    ) -> None:
        self._model = model
        self._assignments = assignments
        self._audit = auditor or Auditor()
        self._redactor = redactor or PatternRedactor()

    def process(self, command: Command) -> Cleared | Rejected:
        # Stage 1: redact. Types and counts to the audit; never values.
        text, redactions = self._redactor.redact(command.text)
        self._audit.record(
            {
                "stage": "redact",
                "user_id": command.user_id,
                "redaction_types": sorted({r.type for r in redactions}),
                "redaction_count": len(redactions),
            }
        )

        # Stage 2: screen the redacted text. A hit terminates the walk here;
        # in particular, flagged text never reaches the classifier's model call.
        verdict = screen(text)
        if verdict.flagged:
            classes = sorted({m.injection_class for m in verdict.matches})
            self._audit.record(
                {
                    "stage": "injection_screen",
                    "user_id": command.user_id,
                    "decision": "rejected",
                    "classes": classes,
                    "snippets": [m.snippet for m in verdict.matches],
                }
            )
            return Rejected(
                stage="injection_screen",
                reason=f"flagged: {', '.join(classes)}",
                user_message=_BLOCKED,
            )
        self._audit.record(
            {"stage": "injection_screen", "user_id": command.user_id, "decision": "clean"}
        )

        # Stage 3: classify. The first model contact in the pipeline, and it
        # sees only redacted, screened text. UNCLEAR asks; it never guesses.
        intent = classify(self._model, text)
        self._audit.record(
            {
                "stage": "classify",
                "user_id": command.user_id,
                "skill": intent.skill.value,
                "confidence": intent.confidence,
            }
        )
        if intent.skill is Skill.UNCLEAR:
            return Rejected(stage="classify", reason="unclear intent", user_message=_CLARIFY)

        # Stage 4: RBAC on the classified skill. Default deny throughout.
        role = resolve_role(command.user_id, self._assignments)
        allowed = decide(intent.skill.value, role)
        self._audit.record(
            {
                "stage": "rbac",
                "user_id": command.user_id,
                "role": role,
                "skill": intent.skill.value,
                "decision": "allow" if allowed else "deny",
            }
        )
        if not allowed:
            return Rejected(
                stage="rbac",
                reason=f"role {role} denied skill {intent.skill.value}",
                user_message=_DENIED,
            )

        self._audit.record(
            {
                "stage": "cleared",
                "user_id": command.user_id,
                "role": role,
                "skill": intent.skill.value,
            }
        )
        return Cleared(skill=intent.skill, text=text, role=role, user_id=command.user_id)

    def screen_context(self, chunks: list) -> list[int]:
        """Indirect-vector screen for retrieved chunks; returns offending indices.

        The engine calls this before context injection (Phase 2 retrieval
        skills). Same rules as the direct screen — a poisoned document is an
        instruction channel too — and each hit is audited with the chunk's
        provenance, which is the interesting part for the trail.
        """
        offending = []
        for i, chunk in enumerate(chunks):
            verdict = screen(getattr(chunk, "text", ""))
            if verdict.flagged:
                self._audit.record(
                    {
                        "stage": "context_screen",
                        "decision": "rejected",
                        "uri": getattr(chunk, "uri", ""),
                        "classes": sorted({m.injection_class for m in verdict.matches}),
                    }
                )
                offending.append(i)
        return offending

    def outbound(self, text: str) -> str:
        """Belt-and-braces redaction on the reply path — structured PII only.

        The engine should have nothing to redact here — its inputs were
        already clean — but "PII asserted absent downstream" is a property of
        the boundary, not a hope about the middle, so the reply passes the
        redactor on the way out.

        It uses redact_structured, not redact, deliberately. A user's person
        name cannot reach this path: inbound redaction stripped it before the
        model saw the request, so the model never held it to echo back. What
        the reply DOES contain is corpus proper nouns — deployment-model names,
        certification tiers, customer descriptors — that the name heuristic
        reads as person names and shreds, turning a grounded answer into
        [REDACTED:person_name] noise. The structured detectors (cards, NINOs,
        emails, IBANs) carry near-zero false-positive rate and are the part
        worth keeping outbound; the name pass adds no recall here and only
        destroys the reply.
        """
        redacted, _ = self._redactor.redact_structured(text)
        return redacted
