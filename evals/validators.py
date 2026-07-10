"""Content-invariant validator: the transcript front-matter contract in
content/schema.md (section 3), made executable.

Deterministic and model-free, so it runs both as a pytest gate and as the eval
harness pre-flight:  uv run python -m evals.validators  (exit 0 if all valid).

The pure core is validate_text(text, expected_id); the Path and corpus layers
wrap it so the checks themselves need no filesystem.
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
    # t01-meridian-clean.md -> t01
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


def main() -> int:
    results = validate_corpus()
    failed = {p: e for p, e in results.items() if e}
    for p, errs in failed.items():
        for e in errs:
            print(f"FAIL {p.name}: {e}")
    print(f"\n{len(results) - len(failed)}/{len(results)} transcripts valid.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
