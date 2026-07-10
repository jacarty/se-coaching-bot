"""Content-invariant tests (JAM-290 pre-flight).

Test-first: each case feeds a deliberately-broken front-matter string and asserts
the matching invariant fires. The real corpus is asserted clean at the end.
"""

import textwrap

import pytest

from evals import validators
from evals.validators import transcripts_dir, validate_corpus, validate_text

# A minimal valid transcript front-matter (Meridian -> banking, all covered, no gaps).
VALID = textwrap.dedent(
    """\
    ---
    transcript_id: t01
    customer: Meridian Bank
    vertical: banking
    command: qualify
    ground_truth:
      metrics: covered
      economic_buyer: covered
      decision_criteria: covered
      decision_process: covered
      paper_process: covered
      identified_pain: covered
      champion: covered
      competition: covered
    gaps: []
    expected_next_step: "confirm timeline"
    notes: "clean baseline"
    ---
    # body
    """
)


def _mutate(old: str, new: str) -> str:
    return VALID.replace(old, new)


def test_valid_baseline_passes():
    assert validate_text(VALID, "t01") == []


def test_inv1_parse():
    errs = validate_text("no front matter here", "t01")
    assert any("invariant 1" in e for e in errs)


def test_inv2_required_keys():
    errs = validate_text(VALID.replace('notes: "clean baseline"\n', ""), "t01")
    assert any("invariant 2" in e and "notes" in e for e in errs)


def test_inv3_ground_truth_keys():
    # Drop one MEDDPICC key.
    errs = validate_text(_mutate("  competition: covered\n", ""), "t01")
    assert any("invariant 3" in e for e in errs)


def test_inv4_bad_score():
    errs = validate_text(_mutate("metrics: covered", "metrics: unknown"), "t01")
    assert any("invariant 4" in e for e in errs)


def test_inv5_partial_not_listed():
    # metrics scored partial but gaps stays empty.
    errs = validate_text(_mutate("metrics: covered", "metrics: partial"), "t01")
    assert any("invariant 5" in e and "not listed" in e for e in errs)


def test_inv5_listed_but_not_partial_or_gap():
    broken = _mutate("gaps: []", "gaps:\n  - element: champion\n    severity: high")
    errs = validate_text(broken, "t01")
    assert any("invariant 5" in e and "listed but not" in e for e in errs)


def test_inv5_duplicate_entry():
    broken = _mutate("metrics: covered", "metrics: gap").replace(
        "gaps: []",
        "gaps:\n  - element: metrics\n    severity: high\n  - element: metrics\n    severity: low",
    )
    errs = validate_text(broken, "t01")
    assert any("invariant 5" in e and "duplicate" in e for e in errs)


def test_inv6_vertical_mismatch():
    errs = validate_text(_mutate("vertical: banking", "vertical: retail"), "t01")
    assert any("invariant 6" in e for e in errs)


def test_inv7_id_mismatch():
    errs = validate_text(VALID, "t99")
    assert any("invariant 7 (id)" in e for e in errs)


def test_inv8_bad_severity():
    broken = _mutate("metrics: covered", "metrics: gap").replace(
        "gaps: []",
        "gaps:\n  - element: metrics\n    severity: critical",
    )
    errs = validate_text(broken, "t01")
    assert any("invariant 8" in e for e in errs)


def test_inv7_uniqueness(tmp_path):
    body = VALID.replace("# body\n", "")
    (tmp_path / "t01-a.md").write_text(body, encoding="utf-8")
    (tmp_path / "t01-b.md").write_text(body, encoding="utf-8")  # same id t01
    results = validate_corpus(tmp_path)
    assert any("invariant 7 (unique)" in e for errs in results.values() for e in errs)


# --- the real corpus must be clean ------------------------------------------

_CORPUS = sorted(transcripts_dir().glob("t*.md"))


def test_corpus_present():
    assert _CORPUS, "no transcripts under content/eval/transcripts"


@pytest.mark.parametrize("path", _CORPUS, ids=lambda p: p.name)
def test_real_transcript_valid(path):
    errs = validators.validate_transcript(path)
    assert not errs, "; ".join(errs)
