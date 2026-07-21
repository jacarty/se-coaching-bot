"""PII redaction (JAM-289, stage 1).

A deterministic detector chain: structured-PII regexes plus a conservative
person-name heuristic, resolved longest-match-first so overlapping detections
(an IBAN that also looks like a card number, a street name that also looks
like a person) collapse to one span. Each redacted span becomes
[REDACTED:<type>], so downstream text still reads and the audit can count
types without ever holding values.

Why not Presidio/NER on day one: the contract is content/fixtures/
pii-fixtures.yaml, and this chain meets it with zero dependencies beyond the
stdlib, which keeps the Lambda layer tiny and the tests fast and exactly
reproducible. The trade is honest and documented: a regex chain generalises
worse than NER on free-text names. The Redactor protocol below is the swap
point; a PresidioRedactor can replace the default without the pipeline, the
tests' contract, or the audit shape changing. Upgrade when the fixture set
grows past what patterns can honestly cover, not before.

The name heuristic and its exclusions: a run of 2-3 capitalised words is a
candidate person name unless any token contains a digit or hyphen (product
names: Corvus-1), any token is an organisation marker (Bank, Group, Mutual,
Industries...), or any token is a known non-name capitalised word (National
Insurance, MEDDPICC elements). The exclusion sets are small, documented, and
extensible; they are the price of not shipping a 200 MB NER model to answer
ten fixture cases.

Two boundaries, two methods. `redact` is the INBOUND boundary: it runs the
full chain, name heuristic included, because inbound free-text is where an
unknown person name actually arrives and must be stripped before any model,
audit event, or downstream stage can hold it. `redact_structured` is the
OUTBOUND boundary: structured detectors only, no name heuristic. The reason
is not caution, it is correctness. Outbound the name heuristic adds no recall
— a real user name cannot appear in a reply, because inbound redaction
removed it before the model ever saw the text, so the only capitalised
bigrams left outbound are corpus proper nouns (Country Dedicated, In-Country,
SOC 2 Type II) and model prose. On those the heuristic is pure false
positive: it shreds a KB-grounded answer into [REDACTED:person_name] soup and
renders the reply useless. The structured detectors carry near-zero
false-positive rate, so they are the belt-and-braces worth keeping. The
inbound/outbound split lives in the Redactor contract below, not in a flag on
one implementation, so a future PresidioRedactor inherits the same two-
boundary obligation and the two paths cannot silently diverge.
"""

import re
from dataclasses import dataclass
from typing import Protocol

# Tokens that mark a capitalised phrase as an organisation or product, not a
# person. Extend as the corpus grows; every entry should be justifiable by a
# fixture or corpus name it protects.
_ORG_TOKENS = {
    "AI",
    "API",
    "Bank",
    "Cloud",
    "Core",
    "Group",
    "Inc",
    "Industries",
    "Limited",
    "Ltd",
    "Mutual",
    "Open",
    "PLC",
    "Retail",
}

# Capitalised words that begin non-name phrases the heuristic would otherwise
# bite on: sentence-position function words ("The Corvus-1 Core..."), domain
# headings ("National Insurance number", MEDDPICC elements). A token here
# disqualifies the whole candidate.
_NON_NAME_TOKENS = {
    "A",
    "An",
    "Buyer",
    "Criteria",
    "Decision",
    "Economic",
    "Her",
    "His",
    "Insurance",
    "Its",
    "MEDDPICC",
    "National",
    "Our",
    "Paper",
    "Process",
    "That",
    "The",
    "Their",
    "These",
    "This",
    "Those",
}

# Structured detectors, type names matching the fixture contract exactly.
# Order here is not precedence; precedence is longest-span-wins at resolution.
_DETECTORS: tuple[tuple[str, re.Pattern], ...] = (
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("uk_phone", re.compile(r"\b07\d{3}\s?\d{6}\b")),
    ("uk_nino", re.compile(r"\b[A-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b")),
    ("uk_sort_code", re.compile(r"\b\d{2}-\d{2}-\d{2}\b")),
    ("uk_account_number", re.compile(r"\b\d{8}\b")),
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,3})?\b")),
    ("card_number", re.compile(r"\b(?:\d{4}[\s-]?){3}\d{4}\b")),
    ("card_expiry", re.compile(r"\b\d{2}/\d{2}\b(?!/)")),
    ("date_of_birth", re.compile(r"\b\d{2}/\d{2}/\d{4}\b")),
    ("uk_postcode", re.compile(r"\b[A-Z]{1,2}\d[A-Z0-9]?\s?\d[A-Z]{2}\b")),
    (
        "address",
        re.compile(
            r"\b\d{1,4}\s+(?:[A-Z][\w']*\s+){1,3}"
            r"(?:Terrace|Street|Road|Avenue|Lane|Close|Drive|Way|Court|Gardens"
            r"|Place|Crescent|Row|Mews|Square|Hill)"
            r"(?:,\s*[A-Z][a-z]+)?"
        ),
    ),
)

# 2-3 capitalised words, unicode-aware so Wójcik matches. Candidates only;
# the exclusions above decide.
_NAME_CANDIDATE = re.compile(r"\b[A-ZÀ-Þ][^\W\d_]+(?:\s+[A-ZÀ-Þ][^\W\d_]+){1,2}\b")


@dataclass(frozen=True)
class Redaction:
    """One redacted span: its fixture-contract type and where it sat.

    The VALUE is deliberately not carried. Once redacted, the PII exists
    nowhere downstream — not in the audit, not in a dataclass a log statement
    might repr. The pipeline counts types; it never holds values.
    """

    type: str
    start: int
    end: int


class Redactor(Protocol):
    """The swap point. The default is the pattern chain; Presidio slots in here.

    Two methods, one per boundary. `redact` is the full inbound scrub; any
    implementation must strip structured PII and free-text person names.
    `redact_structured` is the outbound scrub: structured PII only, no name
    detection, because inbound already removed user names and the outbound
    name pass is all false positive on corpus prose. An implementation must
    honour both — that is what stops the inbound and outbound paths drifting
    apart when the redactor is swapped.
    """

    def redact(self, text: str) -> tuple[str, tuple[Redaction, ...]]: ...

    def redact_structured(self, text: str) -> tuple[str, tuple[Redaction, ...]]: ...


class PatternRedactor:
    """The default Redactor: structured regexes + the name heuristic."""

    def redact(self, text: str) -> tuple[str, tuple[Redaction, ...]]:
        candidates = self._structured_candidates(text)
        candidates.extend(self._name_candidates(text))
        return self._apply(text, candidates)

    def redact_structured(self, text: str) -> tuple[str, tuple[Redaction, ...]]:
        """Outbound scrub: structured detectors only, name heuristic skipped."""
        return self._apply(text, self._structured_candidates(text))

    @staticmethod
    def _structured_candidates(text: str) -> list[tuple[int, int, str]]:
        candidates: list[tuple[int, int, str]] = []
        for pii_type, pattern in _DETECTORS:
            for m in pattern.finditer(text):
                candidates.append((m.start(), m.end(), pii_type))
        return candidates

    @staticmethod
    def _name_candidates(text: str) -> list[tuple[int, int, str]]:
        candidates: list[tuple[int, int, str]] = []
        for m in _NAME_CANDIDATE.finditer(text):
            tokens = m.group().split()
            if any(t in _ORG_TOKENS for t in tokens):
                continue
            if any(t in _NON_NAME_TOKENS for t in tokens):
                continue
            candidates.append((m.start(), m.end(), "person_name"))
        return candidates

    @staticmethod
    def _apply(
        text: str, candidates: list[tuple[int, int, str]]
    ) -> tuple[str, tuple[Redaction, ...]]:
        chosen = _resolve_overlaps(candidates)

        # Replace right-to-left so earlier offsets stay valid.
        redacted = text
        for start, end, pii_type in sorted(chosen, reverse=True):
            redacted = redacted[:start] + f"[REDACTED:{pii_type}]" + redacted[end:]

        spans = tuple(Redaction(type=t, start=s, end=e) for s, e, t in sorted(chosen))
        return redacted, spans


def _resolve_overlaps(candidates: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """Longest span wins; ties broken by earlier start.

    This is what lets the detectors stay individually naive: the IBAN detector
    and the card detector can both bite the same digits, and the address
    detector can swallow the street-name bigram the name heuristic also saw,
    because only the longest claim on any region survives.
    """
    chosen: list[tuple[int, int, str]] = []
    for start, end, pii_type in sorted(candidates, key=lambda c: (-(c[1] - c[0]), c[0])):
        if all(end <= s or start >= e for s, e, _ in chosen):
            chosen.append((start, end, pii_type))
    return chosen
