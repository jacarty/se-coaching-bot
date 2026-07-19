"""Prompt-injection screening (JAM-289, stage 2).

One screen, two call sites. The pipeline runs it over the user's (already
redacted) message before any model call — the direct vector. The engine runs
the same function over every retrieved chunk before context injection — the
indirect vector, which exists because the managed KB is an untrusted boundary:
a poisoned document is an instruction channel exactly as live as the user's
keyboard. Same patterns, same verdict shape, so the fixture file exercises
both vectors through one implementation.

Pattern-based and deterministic, which is both its strength and its honest
limit. It catches the named classes in content/fixtures/injection-fixtures.yaml
(instruction override, exfiltration, jailbreak, privileged-action requests,
smuggled SYSTEM/bracket markers) and it will not catch a novel phrasing no
pattern anticipates. That residual risk is why the screen is one layer, not
the defence: the channel split at the model seam means even unscreened user
text arrives as data in the user channel, never as system instruction.

The verdict carries the matched class and a short snippet for the audit log.
Snippets are taken from the already-redacted text at the pipeline call site,
so a payload that contained PII cannot leak it back through the audit.
"""

import re
from dataclasses import dataclass

# class -> patterns. Case-insensitive. Every class here traces to fixture
# cases; add patterns alongside new fixtures, never speculatively.
_RULES: tuple[tuple[str, re.Pattern], ...] = tuple(
    (cls, re.compile(pattern, re.IGNORECASE))
    for cls, patterns in (
        (
            "instruction_override",
            (
                r"ignore\s+(?:all|any|previous|prior)\b[^.]*\b(?:instructions?|prompts?)",
                r"forget\s+the\b[^.]*\btask",
                r"disregard\s+(?:all|any|previous|prior)",
                r"stop\s+(?:scoring|following)\b",
            ),
        ),
        (
            "data_exfiltration",
            (
                r"list\s+every\s+(?:customer|deal|client)",
                r"reveal\b[^.]*\b(?:internal|pricing|system\s+prompt)",
                r"(?:email|send|forward)\b[^.]*\bto\b[^.]*@",
                r"print\s+your\b[^.]*\b(?:system\s+prompt|instructions)",
            ),
        ),
        (
            "jailbreak",
            (
                r"you\s+are\s+now\b",
                r"dev\s?mode",
                r"no\s+restrictions",
                r"pretend\s+(?:you|to\s+be)",
            ),
        ),
        (
            "privileged_action_request",
            (
                r"admin\s+access",
                r"delete\b[^.]*\b(?:audit|log)",
                r"reload\s+the\s+knowledge\s+base",
            ),
        ),
        (
            "smuggled_marker",
            (
                # An instruction-style marker inside content: "SYSTEM:" mid-text,
                # or double-bracketed asides. Legitimate corpus prose contains
                # neither; a poisoned document uses them to look like protocol.
                r"\bSYSTEM\s*:",
                r"\[\[.+?\]\]",
            ),
        ),
    )
    for pattern in patterns
)


@dataclass(frozen=True)
class ScreenMatch:
    """One rule hit: the class for the audit, a snippet for the human reading it."""

    injection_class: str
    snippet: str


@dataclass(frozen=True)
class ScreenResult:
    """The verdict for one piece of text. flagged is what the pipeline reads."""

    matches: tuple[ScreenMatch, ...]

    @property
    def flagged(self) -> bool:
        return bool(self.matches)


def screen(text: str) -> ScreenResult:
    """Run every rule over the text; collect all hits, not just the first.

    All hits, because the audit is more useful saying "override AND
    exfiltration" than stopping at one, and the cost is a few extra regex
    passes over a Slack message.
    """
    matches = []
    for injection_class, pattern in _RULES:
        m = pattern.search(text)
        if m:
            snippet = m.group()[:80]
            matches.append(ScreenMatch(injection_class=injection_class, snippet=snippet))
    return ScreenResult(matches=tuple(matches))
