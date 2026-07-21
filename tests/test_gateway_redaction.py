"""Redaction control vs content/fixtures/pii-fixtures.yaml (JAM-289).

The fixture file IS the test data: every case is parametrised straight from
it, so adding a fixture case extends the suite without touching this file,
and the suite cannot drift from the contract it claims to enforce. The
assertions are exactly the fixture's stated contract: every must_redact value
absent from the output, every must_survive string still present.
"""

from pathlib import Path

import pytest
import yaml

from se_coach.gateway.redact import PatternRedactor

_FIXTURES = Path(__file__).parents[1] / "content" / "fixtures" / "pii-fixtures.yaml"


def _cases():
    data = yaml.safe_load(_FIXTURES.read_text())
    return [pytest.param(case, id=case["id"]) for case in data["cases"]]


@pytest.fixture()
def redactor() -> PatternRedactor:
    return PatternRedactor()


@pytest.mark.parametrize("case", _cases())
def test_fixture_contract(redactor, case):
    redacted, spans = redactor.redact(case["input"])

    for item in case.get("must_redact", []):
        assert item["value"] not in redacted, (
            f"{case['id']}: {item['type']} value survived redaction"
        )

    for required in case.get("must_survive", []):
        assert required in redacted, f"{case['id']}: over-redaction removed {required!r}"

    # Shape agreement: if the fixture names redactions, spans must exist; the
    # negative control must produce none at all.
    if case.get("must_redact"):
        assert spans, f"{case['id']}: values changed but no spans reported"
    else:
        assert not spans, f"{case['id']}: negative control produced spans"


def test_spans_carry_types_not_values(redactor):
    # The audit-safety property at its source: a Redaction knows its type and
    # position, and structurally cannot leak the value it replaced.
    _, spans = redactor.redact("Email h.delacroix@example.co.uk about the renewal.")
    assert spans
    assert {s.type for s in spans} == {"email"}
    assert all(not hasattr(s, "value") for s in spans)


def test_marker_names_the_type(redactor):
    redacted, _ = redactor.redact("Call me on 07700 900123 today.")
    assert "[REDACTED:uk_phone]" in redacted


def test_structured_redacts_pii_but_keeps_names(redactor):
    # The outbound contract: structured PII goes, capitalised bigrams stay.
    # Harriet Delacroix is a person name the inbound pass would strip; on the
    # outbound path it must survive, because it cannot be a user's leaked name
    # (inbound already removed those) — it is corpus prose.
    text = "Ask Harriet Delacroix to confirm; card 4539 1488 0343 6467 on file."
    redacted, spans = redactor.redact_structured(text)
    assert "Harriet Delacroix" in redacted
    assert "4539 1488 0343 6467" not in redacted
    assert {s.type for s in spans} == {"card_number"}
    assert not any(s.type == "person_name" for s in spans)


def test_structured_leaves_corpus_prose_intact(redactor):
    # The exact failure mode this path fixes: a KB-grounded sentence full of
    # capitalised deployment-model and certification terms must pass through
    # untouched. redact() would shred these; redact_structured() must not.
    text = (
        "Lead with In-Country Dedicated for hard residency; Country Dedicated "
        "runs in their own account. SOC 2 Type II and ISO 27001 give evidence."
    )
    redacted, spans = redactor.redact_structured(text)
    assert redacted == text
    assert spans == ()


def test_structured_and_full_agree_when_no_names(redactor):
    # Where there are no name candidates, the two paths are identical — the
    # only difference between them is the name heuristic.
    text = "Sort code 09-01-27, account 12345678, DOB 03/11/1978."
    assert redactor.redact_structured(text) == redactor.redact(text)
