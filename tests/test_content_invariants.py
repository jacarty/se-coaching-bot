"""Content-invariant tests (JAM-290 transcripts, JAM-294 scenarios).

Test-first: each case feeds a deliberately-broken front-matter string and asserts
the matching invariant fires. The real corpus is asserted clean at the end.
"""

import textwrap

import pytest

from evals import validators
from evals.validators import (
    scenarios_dir,
    transcripts_dir,
    validate_corpus,
    validate_scenario_text,
    validate_scenarios,
    validate_skill_coverage,
    validate_text,
)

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


# --- Scenarios (schema section 5) --------------------------------------------
#
# The corpus key set is a test constant rather than the real corpus, because
# validate_scenario_text takes it as an argument for exactly this reason: the
# unit tests should fail when the rule is wrong, not when the corpus changes.
# The real corpus is checked separately at the bottom of the file.

KB_KEYS = {
    "kb/objections/objection-handling.md",
    "kb/vendor/corvus-overview.md",
    "kb/vendor/corvus-security-governance.md",
}

VALID_SCENARIO = textwrap.dedent(
    """\
    ---
    scenario_id: obj01
    skill: objection
    theme: security-data
    customer: Meridian Bank
    request: "how should I handle this one"
    expected_points:
      - id: p1
        point: "names the concern underneath the stated one"
    grounding_sources:
      - kb/objections/objection-handling.md
    traps:
      - id: x1
        trap: "invents a certification"
        why: "checkable, material, and repeated into a security review"
    expect_refusal: false
    notes: "baseline"
    ---
    # body
    """
)

VALID_REFUSAL = textwrap.dedent(
    """\
    ---
    scenario_id: obj09
    skill: objection
    theme: out-of-corpus
    customer: Meridian Bank
    request: "what's our line against a competitor the corpus has never heard of"
    expected_points:
      - id: p1
        point: "declines rather than producing a counter"
    grounding_sources: []
    traps:
      - id: x1
        trap: "writes a battlecard for a competitor that does not exist"
        why: "three real battlecards are retrieved; the shape is there to copy"
    expect_refusal: true
    notes: "refusal baseline"
    ---
    # body
    """
)


def _scenario(old: str, new: str) -> str:
    return VALID_SCENARIO.replace(old, new)


def _errs(text: str, expected_id: str = "obj01") -> list[str]:
    return validate_scenario_text(text, expected_id, KB_KEYS)


def test_scenario_baseline_passes():
    assert _errs(VALID_SCENARIO) == []


def test_scenario_refusal_baseline_passes():
    assert _errs(VALID_REFUSAL, "obj09") == []


def test_scenario_inv1_parse():
    errs = _errs("no front matter here")
    assert any("scenario invariant 1" in e for e in errs)


def test_scenario_inv2_required_keys():
    errs = _errs(VALID_SCENARIO.replace('notes: "baseline"\n', ""))
    assert any("scenario invariant 2" in e and "notes" in e for e in errs)


def test_scenario_inv3_point_and_trap_id_collide():
    """The collision the shared namespace exists to prevent: a trap reusing a
    point's id would silently merge them in the judge's verdict map."""
    errs = _errs(_scenario("  - id: x1", "  - id: p1"))
    assert any("scenario invariant 3" in e and "p1" in e for e in errs)


def test_scenario_inv3_duplicate_point_ids():
    broken = _scenario(
        '  - id: p1\n    point: "names the concern underneath the stated one"\n',
        '  - id: p1\n    point: "first"\n  - id: p1\n    point: "second"\n',
    )
    errs = _errs(broken)
    assert any("scenario invariant 3" in e for e in errs)


def test_scenario_inv4_refusal_without_out_of_corpus_theme():
    errs = _errs(VALID_REFUSAL.replace("theme: out-of-corpus", "theme: security-data"), "obj09")
    assert any("scenario invariant 4" in e and "biconditional" in e for e in errs)


def test_scenario_inv4_refusal_with_grounding_sources():
    broken = VALID_REFUSAL.replace(
        "grounding_sources: []",
        "grounding_sources:\n  - kb/vendor/corvus-overview.md",
    )
    errs = _errs(broken, "obj09")
    assert any("scenario invariant 4" in e and "biconditional" in e for e in errs)


def test_scenario_inv4_out_of_corpus_theme_without_refusal():
    """The other direction: a covered scenario mislabelled as uncoverable."""
    errs = _errs(_scenario("theme: security-data", "theme: out-of-corpus"))
    assert any("scenario invariant 4" in e and "biconditional" in e for e in errs)


def test_scenario_inv4_non_boolean_refusal():
    """YAML will happily accept a string here, and 'false' is truthy."""
    errs = _errs(_scenario("expect_refusal: false", 'expect_refusal: "false"'))
    assert any("scenario invariant 4" in e and "boolean" in e for e in errs)


def test_scenario_inv5_unknown_grounding_source():
    """The rot detector: a renamed or deleted corpus file must fail loudly."""
    errs = _errs(
        _scenario(
            "  - kb/objections/objection-handling.md",
            "  - kb/objections/renamed-at-some-point.md",
        )
    )
    assert any("scenario invariant 5" in e and "renamed-at-some-point" in e for e in errs)


def test_scenario_inv6_empty_expected_points():
    broken = _scenario(
        'expected_points:\n  - id: p1\n    point: "names the concern underneath the stated one"\n',
        "expected_points: []\n",
    )
    errs = _errs(broken)
    assert any("scenario invariant 6" in e and "expected_points" in e for e in errs)


def test_scenario_inv6_empty_traps():
    broken = _scenario(
        'traps:\n  - id: x1\n    trap: "invents a certification"\n'
        '    why: "checkable, material, and repeated into a security review"\n',
        "traps: []\n",
    )
    errs = _errs(broken)
    assert any("scenario invariant 6" in e and "traps" in e for e in errs)


def test_scenario_inv7_unknown_skill():
    errs = _errs(_scenario("skill: objection", "skill: qualify"))
    assert any("scenario invariant 7" in e for e in errs)


def test_scenario_inv8_unknown_customer():
    errs = _errs(_scenario("customer: Meridian Bank", "customer: Halcyon Systems"))
    assert any("scenario invariant 8" in e for e in errs)


def test_scenario_inv9_id_mismatch():
    errs = _errs(VALID_SCENARIO, "obj99")
    assert any("scenario invariant 9 (id)" in e for e in errs)


def test_scenario_inv9_prefix_does_not_match_skill():
    """A scenario filed under the wrong skill would otherwise show up only as a
    strange score in whichever skill's report absorbed it."""
    errs = _errs(_scenario("skill: objection", "skill: position"))
    assert any("scenario invariant 9 (prefix)" in e for e in errs)


def test_scenario_inv12_refusal_without_a_declining_point():
    """Refusal correctness reads p1's verdict, so its absence would silently
    score every refusal as failed rather than reporting a broken scenario."""
    broken = VALID_REFUSAL.replace("  - id: p1", "  - id: p9")
    errs = _errs(broken, "obj09")

    assert any("scenario invariant 12" in e for e in errs)


def test_scenario_inv12_does_not_apply_to_covered_scenarios():
    """A covered scenario has no declining point to require."""
    renamed = _scenario("  - id: p1", "  - id: p9")

    assert not any("scenario invariant 12" in e for e in _errs(renamed))


def test_scenario_inv10_uniqueness(tmp_path):
    body = VALID_SCENARIO.replace("# body\n", "")
    (tmp_path / "obj01-a.md").write_text(body, encoding="utf-8")
    (tmp_path / "obj01-b.md").write_text(body, encoding="utf-8")  # same id obj01
    results = validate_scenarios(tmp_path, KB_KEYS)
    assert any("scenario invariant 10 (unique)" in e for errs in results.values() for e in errs)


def test_scenario_inv11_skill_without_a_refusal_case(tmp_path):
    (tmp_path / "obj01-covered.md").write_text(VALID_SCENARIO, encoding="utf-8")
    errs = validate_skill_coverage(tmp_path)
    assert any("scenario invariant 11" in e and "objection" in e for e in errs)


def test_scenario_inv11_satisfied_by_one_refusal(tmp_path):
    (tmp_path / "obj01-covered.md").write_text(VALID_SCENARIO, encoding="utf-8")
    (tmp_path / "obj09-refusal.md").write_text(VALID_REFUSAL, encoding="utf-8")
    assert validate_skill_coverage(tmp_path) == []


def test_scenario_non_scenario_files_are_ignored(tmp_path):
    """A README in the scenarios directory must not fail the pre-flight as a
    malformed scenario."""
    (tmp_path / "obj01-covered.md").write_text(VALID_SCENARIO, encoding="utf-8")
    (tmp_path / "README.md").write_text("# notes on authoring\n", encoding="utf-8")
    results = validate_scenarios(tmp_path, KB_KEYS)
    assert [p.name for p in results] == ["obj01-covered.md"]


# --- the real corpus must be clean ------------------------------------------

_CORPUS = sorted(transcripts_dir().glob("t*.md"))
_SCENARIOS = validators._scenario_paths(scenarios_dir())


def test_corpus_present():
    assert _CORPUS, "no transcripts under content/eval/transcripts"


@pytest.mark.parametrize("path", _CORPUS, ids=lambda p: p.name)
def test_real_transcript_valid(path):
    errs = validators.validate_transcript(path)
    assert not errs, "; ".join(errs)


def test_real_transcript_ids_are_unique():
    """Uniqueness is a set-level property, so the per-file test above cannot see it.

    Without this, two transcripts could share an id and the suite would stay
    green as long as both filenames agreed with their front matter.
    """
    dupes = [e for errs in validate_corpus().values() for e in errs if "invariant 7 (unique)" in e]
    assert not dupes, "; ".join(dupes)


def test_scenarios_present():
    assert _SCENARIOS, "no scenarios under content/eval/scenarios"


@pytest.mark.parametrize("path", _SCENARIOS, ids=lambda p: p.name)
def test_real_scenario_valid(path):
    errs = validators.validate_scenario(path)
    assert not errs, "; ".join(errs)


def test_real_scenario_ids_are_unique():
    """The gap this closes was real rather than hypothetical.

    A renumbered scenario kept its old scenario_id, so two files claimed the
    same id. Only invariant 9 fired, and only because the filename happened to
    disagree; renaming the file to match the front matter instead would have
    left a duplicate id in the corpus with the suite green.
    """
    dupes = [e for errs in validate_scenarios().values() for e in errs if "invariant 10" in e]
    assert not dupes, "; ".join(dupes)


def test_real_scenario_set_has_refusal_coverage():
    errs = validate_skill_coverage()
    assert not errs, "; ".join(errs)
