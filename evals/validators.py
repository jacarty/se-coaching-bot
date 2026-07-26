"""Content-invariant validator: the front-matter contracts in content/schema.md
made executable — transcripts (section 3) and scenarios (section 5).

Deterministic and model-free, so it runs both as a pytest gate and as the eval
harness pre-flight:  uv run python -m evals.validators  (exit 0 if all valid).

The pure cores are validate_text(text, expected_id) for transcripts and
validate_scenario_text(text, expected_id, kb_keys) for scenarios; the Path and
corpus layers wrap them so the checks themselves need no filesystem. The
scenario core takes the corpus key set as an argument for exactly that reason:
invariant 5 is a question about the corpus, and passing the answer in keeps the
check testable without one.

Error strings are prefixed 'invariant N' for transcripts and 'scenario
invariant N' for scenarios. Both schema sections number from 1, so the prefix is
what stops a test asserting on the wrong artefact's rule.
"""

import sys
from pathlib import Path

import yaml

REQUIRED_KEYS = [
    "transcript_id",
    "customer",
    "vertical",
    "command",
    "ground_truth",
    "gaps",
    "expected_next_step",
    "notes",
]

MEDDPICC_KEYS = [
    "metrics",
    "economic_buyer",
    "decision_criteria",
    "decision_process",
    "paper_process",
    "identified_pain",
    "champion",
    "competition",
]

VALID_SCORES = {"covered", "partial", "gap"}
VALID_SEVERITY = {"high", "medium", "low"}

# Customer -> vertical. Source of truth: content/kb/00-taxonomy.md. Hardcoded for
# four rows rather than parsed: fewer moving parts, at the cost of a coupling that
# must be kept in step with the taxonomy. Matched on the leading token so
# "Thornbury Retail" and "Thornbury Retail Group" both resolve.
CUSTOMER_VERTICAL = {
    "Meridian": "banking",
    "Ashworth": "insurance",
    "Thornbury": "retail",
    "Draycott": "manufacturing",
}

# --- Scenario vocabulary (schema section 4) ---

SCENARIO_REQUIRED_KEYS = [
    "scenario_id",
    "skill",
    "theme",
    "customer",
    "request",
    "expected_points",
    "grounding_sources",
    "traps",
    "expect_refusal",
    "notes",
]

# skill -> scenario_id prefix. The prefix is what makes invariant 9 catch a
# scenario filed under the wrong skill, which would otherwise only show up as a
# strange score in whichever skill's report absorbed it.
SKILL_PREFIX = {
    "objection": "obj",
    "position": "pos",
    "demo_plan": "dem",
}

# Reserved theme for scenarios the corpus deliberately cannot answer. Half of
# the invariant 4 biconditional.
OUT_OF_CORPUS = "out-of-corpus"

# By convention (schema section 4), p1 of an expect_refusal scenario is the
# point that states the corpus cannot answer. Refusal correctness reads that
# one verdict, so the id is a contract rather than an ordering. Invariant 12
# enforces its presence; that it says the right thing is a review matter.
DECLINING_POINT = "p1"


def parse_front_matter(text: str) -> dict:
    """Return the YAML front-matter block as a mapping.

    Raises ValueError if the file does not open with a closed ``---`` fence or the
    block does not parse to a mapping.
    """
    if not text.startswith("---"):
        raise ValueError("file does not begin with a '---' front-matter fence")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("front-matter fence is not closed")
    loaded = yaml.safe_load(parts[1])
    if not isinstance(loaded, dict):
        raise ValueError("front-matter did not parse to a mapping")
    return loaded


def _expected_vertical(customer: object) -> str | None:
    if not isinstance(customer, str):
        return None
    return next(
        (v for pfx, v in CUSTOMER_VERTICAL.items() if customer.startswith(pfx)),
        None,
    )


def validate_text(text: str, expected_id: str) -> list[str]:
    """Validate one transcript's front-matter. Returns every error, not just the first.

    Covers invariants 1-6 and 8, plus the id half of 7. Corpus-wide uniqueness
    (the rest of 7) is checked in validate_corpus.
    """
    errors: list[str] = []

    # 1: front-matter parses to a mapping.
    try:
        fm = parse_front_matter(text)
    except ValueError as exc:
        return [f"invariant 1 (parse): {exc}"]

    # 2: required keys present.
    missing = [k for k in REQUIRED_KEYS if k not in fm]
    if missing:
        errors.append(f"invariant 2 (required keys): missing {missing}")

    # 3 + 4: ground_truth is exactly the eight MEDDPICC keys, each a valid score.
    gt = fm.get("ground_truth")
    if not isinstance(gt, dict):
        errors.append("invariant 3 (ground_truth): not a mapping")
        gt = {}
    else:
        extra = sorted(set(gt) - set(MEDDPICC_KEYS))
        absent = sorted(set(MEDDPICC_KEYS) - set(gt))
        if extra or absent:
            errors.append(f"invariant 3 (ground_truth keys): extra={extra} missing={absent}")
        for element, score in gt.items():
            if score not in VALID_SCORES:
                errors.append(
                    f"invariant 4 (score): {element}={score!r} not in {sorted(VALID_SCORES)}"
                )

    # 5: gap-list reconciliation (two-way, exactly once).
    gaps = fm.get("gaps") or []
    scored_gap = {e for e, s in gt.items() if s in {"partial", "gap"}}
    if not isinstance(gaps, list):
        errors.append("invariant 5 (gaps): not a list")
    else:
        listed: list[str] = []
        for entry in gaps:
            if not isinstance(entry, dict) or "element" not in entry:
                errors.append(f"invariant 5 (gaps): malformed entry {entry!r}")
                continue
            listed.append(entry["element"])
            if entry.get("severity") not in VALID_SEVERITY:
                errors.append(
                    f"invariant 8 (severity): {entry['element']}="
                    f"{entry.get('severity')!r} not in {sorted(VALID_SEVERITY)}"
                )
        listed_set = set(listed)
        if len(listed) != len(listed_set):
            dupes = sorted({e for e in listed if listed.count(e) > 1})
            errors.append(f"invariant 5 (gaps): duplicate entries {dupes}")
        if unlisted := sorted(scored_gap - listed_set):
            errors.append(f"invariant 5 (gaps): partial/gap not listed {unlisted}")
        if spurious := sorted(listed_set - scored_gap):
            errors.append(f"invariant 5 (gaps): listed but not partial/gap {spurious}")

    # 6: vertical matches customer.
    customer = fm.get("customer", "")
    expected = _expected_vertical(customer)
    if expected is None:
        errors.append(f"invariant 6 (customer): unknown customer {customer!r}")
    elif fm.get("vertical") != expected:
        errors.append(
            f"invariant 6 (vertical): {customer!r} should be {expected!r}, "
            f"got {fm.get('vertical')!r}"
        )

    # 7 (id half): transcript_id matches the filename stem.
    if fm.get("transcript_id") != expected_id:
        errors.append(
            f"invariant 7 (id): transcript_id {fm.get('transcript_id')!r} "
            f"!= filename id {expected_id!r}"
        )

    return errors


def _id_from_filename(path: Path) -> str:
    # t01-meridian-clean.md -> t01; obj02-draycott-training-on-data.md -> obj02
    return path.name.split("-", 1)[0]


def validate_transcript(path: Path) -> list[str]:
    """Validate one transcript file."""
    return validate_text(path.read_text(encoding="utf-8"), _id_from_filename(path))


def transcripts_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "content" / "eval" / "transcripts"


def validate_corpus(directory: Path | None = None) -> dict[Path, list[str]]:
    """Validate every transcript in the directory, including uniqueness (invariant 7)."""
    directory = directory or transcripts_dir()
    paths = sorted(directory.glob("t*.md"))
    results: dict[Path, list[str]] = {p: validate_transcript(p) for p in paths}

    seen: dict[str, Path] = {}
    for p in paths:
        try:
            tid = parse_front_matter(p.read_text(encoding="utf-8")).get("transcript_id")
        except ValueError:
            continue  # already reported as invariant 1
        if tid in seen:
            results[p].append(f"invariant 7 (unique): id {tid!r} also in {seen[tid].name}")
        else:
            seen[tid] = p
    return results


# --- Scenarios (schema section 5) --------------------------------------------


def _entry_ids(entries: object, label: str, errors: list[str]) -> list[str]:
    """Pull the id from each entry in a points/traps list, reporting malformed ones."""
    if not isinstance(entries, list):
        errors.append(f"scenario invariant 6 ({label}): not a list")
        return []
    if not entries:
        errors.append(f"scenario invariant 6 ({label}): empty")
        return []

    ids: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict) or "id" not in entry:
            errors.append(f"scenario invariant 6 ({label}): malformed entry {entry!r}")
            continue
        ids.append(entry["id"])
    return ids


def validate_scenario_text(text: str, expected_id: str, kb_keys: set[str]) -> list[str]:
    """Validate one scenario's front-matter. Returns every error, not just the first.

    Covers per-file invariants 1-9. Uniqueness (10) is checked in
    validate_scenarios and per-skill refusal coverage (11) in
    validate_skill_coverage, because neither is answerable from one file.

    kb_keys is the set of corpus keys that exist, in grounding_sources form
    ("kb/vendor/corvus-overview.md"). Passed in rather than read so the check
    stays pure; kb_keys() builds the real one.
    """
    errors: list[str] = []

    # 1: front-matter parses to a mapping.
    try:
        fm = parse_front_matter(text)
    except ValueError as exc:
        return [f"scenario invariant 1 (parse): {exc}"]

    # 2: required keys present.
    missing = [k for k in SCENARIO_REQUIRED_KEYS if k not in fm]
    if missing:
        errors.append(f"scenario invariant 2 (required keys): missing {missing}")

    # 6 (via helper) + 3: both lists non-empty, and their ids share one
    # collision-free namespace. The judge returns a single id->verdict map, so a
    # collision would silently merge a point with a trap and score neither.
    point_ids = _entry_ids(fm.get("expected_points"), "expected_points", errors)
    trap_ids = _entry_ids(fm.get("traps"), "traps", errors)
    all_ids = point_ids + trap_ids
    if len(all_ids) != len(set(all_ids)):
        dupes = sorted({i for i in all_ids if all_ids.count(i) > 1})
        errors.append(f"scenario invariant 3 (id namespace): duplicate ids {dupes}")

    # 4: the refusal biconditional, all three ways at once.
    refusal = fm.get("expect_refusal")
    theme = fm.get("theme")
    sources = fm.get("grounding_sources")
    if not isinstance(sources, list):
        errors.append("scenario invariant 4 (grounding_sources): not a list")
        sources = []
    if not isinstance(refusal, bool):
        errors.append(f"scenario invariant 4 (expect_refusal): {refusal!r} is not a boolean")
    else:
        signals = {
            "expect_refusal": refusal,
            "theme is out-of-corpus": theme == OUT_OF_CORPUS,
            "grounding_sources empty": not sources,
        }
        if len(set(signals.values())) > 1:
            agree = sorted(k for k, v in signals.items() if v)
            disagree = sorted(k for k, v in signals.items() if not v)
            errors.append(
                f"scenario invariant 4 (refusal biconditional): true for {agree}, "
                f"false for {disagree} — all three must agree"
            )

    # 12: a refusal scenario must carry the declining point. Without it the
    # refusal metric reads a missing verdict, scores pessimistically, and says
    # nothing about why — a silent coupling worth making loud.
    if refusal is True and DECLINING_POINT not in point_ids:
        errors.append(
            f"scenario invariant 12 (declining point): expect_refusal scenario has no "
            f"{DECLINING_POINT!r}; refusal correctness reads that verdict"
        )

    # 5: every grounding source resolves to a real corpus file. This is the one
    # that catches ground truth rotting when a corpus file is renamed.
    for source in sources:
        if source not in kb_keys:
            errors.append(f"scenario invariant 5 (grounding_sources): {source!r} not in content/kb")

    # 7: known skill.
    skill = fm.get("skill")
    if skill not in SKILL_PREFIX:
        errors.append(f"scenario invariant 7 (skill): {skill!r} not in {sorted(SKILL_PREFIX)}")

    # 8: canonical customer.
    customer = fm.get("customer", "")
    if _expected_vertical(customer) is None:
        errors.append(f"scenario invariant 8 (customer): unknown customer {customer!r}")

    # 9: id matches the filename, and carries the skill's prefix.
    scenario_id = fm.get("scenario_id")
    if scenario_id != expected_id:
        errors.append(
            f"scenario invariant 9 (id): scenario_id {scenario_id!r} != filename id {expected_id!r}"
        )
    prefix = SKILL_PREFIX.get(skill)
    if prefix and isinstance(scenario_id, str) and not scenario_id.startswith(prefix):
        errors.append(
            f"scenario invariant 9 (prefix): skill {skill!r} requires a {prefix!r} "
            f"prefix, got {scenario_id!r}"
        )

    return errors


def kb_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "content" / "kb"


def kb_keys(directory: Path | None = None) -> set[str]:
    """Every corpus file, in grounding_sources form: kb/vendor/corvus-overview.md."""
    directory = directory or kb_dir()
    return {f"kb/{p.relative_to(directory).as_posix()}" for p in directory.rglob("*.md")}


def scenarios_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "content" / "eval" / "scenarios"


def _scenario_paths(directory: Path) -> list[Path]:
    """Files whose names carry a known skill prefix.

    Globbing by prefix rather than *.md so a README or a note in the directory
    is ignored rather than failing the pre-flight as a malformed scenario.
    """
    return sorted(p for pfx in SKILL_PREFIX.values() for p in directory.glob(f"{pfx}*.md"))


def validate_scenario(path: Path, keys: set[str] | None = None) -> list[str]:
    """Validate one scenario file."""
    return validate_scenario_text(
        path.read_text(encoding="utf-8"),
        _id_from_filename(path),
        keys if keys is not None else kb_keys(),
    )


def validate_scenarios(
    directory: Path | None = None, keys: set[str] | None = None
) -> dict[Path, list[str]]:
    """Validate every scenario in the directory, including uniqueness (invariant 10)."""
    directory = directory or scenarios_dir()
    keys = keys if keys is not None else kb_keys()
    paths = _scenario_paths(directory)
    results: dict[Path, list[str]] = {p: validate_scenario(p, keys) for p in paths}

    seen: dict[str, Path] = {}
    for p in paths:
        try:
            sid = parse_front_matter(p.read_text(encoding="utf-8")).get("scenario_id")
        except ValueError:
            continue  # already reported as scenario invariant 1
        if sid in seen:
            results[p].append(
                f"scenario invariant 10 (unique): id {sid!r} also in {seen[sid].name}"
            )
        else:
            seen[sid] = p
    return results


def validate_skill_coverage(directory: Path | None = None) -> list[str]:
    """Invariant 11: every skill present in the set has at least one refusal scenario.

    Separate from validate_scenarios because this error belongs to a skill
    rather than to a file, and attaching it to an arbitrary path would be a lie
    about where the problem is. Only skills actually present are required to
    have one, so authoring a skill's set one file at a time is not blocked.
    """
    directory = directory or scenarios_dir()
    present: set[str] = set()
    refusing: set[str] = set()

    for path in _scenario_paths(directory):
        try:
            fm = parse_front_matter(path.read_text(encoding="utf-8"))
        except ValueError:
            continue  # already reported as scenario invariant 1
        skill = fm.get("skill")
        if skill not in SKILL_PREFIX:
            continue  # already reported as scenario invariant 7
        present.add(skill)
        if fm.get("expect_refusal") is True:
            refusing.add(skill)

    return [
        f"scenario invariant 11 (refusal coverage): skill {skill!r} has no "
        f"expect_refusal scenario; the set cannot measure the invention rate it claims to"
        for skill in sorted(present - refusing)
    ]


# --- Pre-flight --------------------------------------------------------------


def _report(label: str, results: dict[Path, list[str]]) -> int:
    failed = {p: e for p, e in results.items() if e}
    for path, errs in failed.items():
        for err in errs:
            print(f"FAIL {path.name}: {err}")
    print(f"{len(results) - len(failed)}/{len(results)} {label} valid.")
    return len(failed)


def main() -> int:
    transcripts = _report("transcripts", validate_corpus())
    scenarios = _report("scenarios", validate_scenarios())

    coverage = validate_skill_coverage()
    for err in coverage:
        print(f"FAIL scenario set: {err}")

    return 1 if (transcripts or scenarios or coverage) else 0


if __name__ == "__main__":
    sys.exit(main())
