"""Run checkpointing (JAM-290, extended for JAM-294 and JAM-295).

A three-model graded run is ~150 sequential model calls over ten-plus
minutes. Without checkpointing, a throttle at minute fourteen loses all of
it — a lesson already paid for once on a 70-question run, and not worth
paying twice.

Every completed (model, item) result is appended to a JSONL file as it lands.
A re-run loads what exists and skips those calls, so an interrupted run
resumes rather than restarts. Append-only and one line per record, so a
process killed mid-write loses at most the record in flight; the file stays
readable.

Two caches, one per graded layer, because they key on different items and a
shared file would make clearing one clear the other.

The key is a field tuple rather than a fixed pair, because "the same item from
the same model" is not the same result when something else about the grading
changed. Both layers key on the judge and on a fingerprint of the judge
configuration, so a change to either misses the cache instead of replaying
stale verdicts under the new setup's name. That failure produces a scorecard
which is wrong rather than absent, and it has happened: a token-limit fix was
cached straight past, and the run that was supposed to verify it replayed the
broken one instead.

An ungraded run leaves the judge fields empty, so it cannot satisfy a later
graded one. That is not a special case; it is the same rule doing the quieter
half of the same job. Without it a resumed graded run finds every transcript
cached, calls no judge at all, and reports no judged rate — absent rather than
wrong, but absent for a reason nothing on the record explains.

The cache is a working artefact, not a result: .eval-cache/ is gitignored.
Scorecards are the durable output.
"""

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

CACHE_DIR = Path(".eval-cache")
QUALIFICATION_CACHE = CACHE_DIR / "qualification.jsonl"
ANSWER_QUALITY_CACHE = CACHE_DIR / "answer_quality.jsonl"

QUALIFICATION_KEY = (
    "model_id",
    "judge_model",
    "judge_config",
    "transcript_id",
)
ANSWER_QUALITY_KEY = (
    "model_id",
    "judge_model",
    "secondary_judge_model",
    "judge_config",
    "scenario_id",
)


def key(*parts: str) -> str:
    """The cache key for a set of field values, in the order the tuple gives."""
    return "|".join(str(p) for p in parts)


def load(
    path: Path | None = None,
    key_fields: tuple[str, ...] = QUALIFICATION_KEY,
) -> dict[str, dict[str, Any]]:
    """Existing records by key. Missing or partial file is fine.

    A truncated final line (killed mid-write) is skipped rather than fatal:
    the point of the cache is to salvage a run, so it must tolerate being
    the casualty of the thing it is salvaging from. A record missing any key
    field is skipped for the same reason, and that also handles records
    written before a key field existed — they cannot be matched, so they are
    re-run rather than misread.
    """
    path = path or QUALIFICATION_CACHE
    if not path.exists():
        return {}
    records: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if any(field not in record for field in key_fields):
            continue
        records[key(*(record[field] for field in key_fields))] = record
    return records


def append(record: Any, path: Path | None = None) -> None:
    """Append one dataclass record, flushed immediately.

    Paths resolve at call time, not at import: a default argument would bind
    QUALIFICATION_CACHE once and quietly ignore any later override, which
    makes the cache location untestable and un-redirectable.
    """
    path = path or QUALIFICATION_CACHE
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(asdict(record), default=str) + "\n")
        handle.flush()


def clear(path: Path | None = None) -> None:
    """Discard the cache so the next run calls every model again."""
    (path or QUALIFICATION_CACHE).unlink(missing_ok=True)
