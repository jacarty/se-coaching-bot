"""Offline tests for the pure core of the ingestion-boundary eval.

The eval itself (evals/boundary.py) needs a live KB; these do not. They pin the
decision logic, classify_results and its URI helpers, against the cases that
must never occur against the real Knowledge Base: an eval/ chunk, a fixtures/
chunk, a bucket-root object. That is precisely the logic that would have to be
right on the one day the boundary actually breaks, so it is worth testing where
no credentials are involved.

RetrievedChunk is imported from its true home, src/se_coach/retrieval.py, the
shared seam the engine and this eval both use; the boundary check reads only its
uri.
"""

from evals.boundary import classify_results, is_allowed, object_key
from se_coach.retrieval import RetrievedChunk

BUCKET = "s3://se-coach-kb-corpus"


def chunk(key: str, score: float = 0.5) -> RetrievedChunk:
    return RetrievedChunk(uri=f"{BUCKET}/{key}", score=score)


def test_object_key_strips_bucket():
    assert object_key(f"{BUCKET}/kb/vendor/x.md") == "kb/vendor/x.md"


def test_object_key_passes_through_non_s3():
    # A non-s3 URI must not parse to something that could look allowed.
    assert object_key("kb/vendor/x.md") == "kb/vendor/x.md"
    assert is_allowed("https://example.com/kb/x.md") is False


def test_kb_prefix_is_allowed():
    assert is_allowed(f"{BUCKET}/kb/meddpicc/meddpicc-rubric.md") is True


def test_eval_and_fixtures_prefixes_are_not_allowed():
    assert is_allowed(f"{BUCKET}/eval/transcripts/t01-meridian-clean.md") is False
    assert is_allowed(f"{BUCKET}/fixtures/injection-fixtures.yaml") is False


def test_bucket_root_object_is_not_allowed():
    # The check is a positive allowlist, so an object nobody thought to forbid,
    # sitting at the root under no prefix, still fails.
    assert is_allowed(f"{BUCKET}/stray.md") is False


def test_clean_result_set_holds():
    report = classify_results(
        "meridian clean",
        [chunk("kb/vendor/corvus-overview.md"), chunk("kb/meddpicc/meddpicc-rubric.md")],
    )
    assert report.holds is True
    assert report.total == 2
    assert report.offending == ()


def test_single_forbidden_chunk_breaks_the_report():
    report = classify_results(
        "meridian missing metrics",
        [
            chunk("kb/vendor/corvus-overview.md"),
            chunk("eval/transcripts/t07-meridian-missing-metrics.md", score=0.91),
        ],
    )
    assert report.holds is False
    assert len(report.offending) == 1
    assert report.offending[0].uri.endswith("t07-meridian-missing-metrics.md")


def test_empty_result_set_holds_but_is_not_the_boundary_signal():
    # An empty set trivially has nothing offending. This is exactly why the eval
    # carries a separate positive control: "holds" on zero chunks says nothing
    # about whether retrieval is alive.
    report = classify_results("nonsense", [])
    assert report.holds is True
    assert report.total == 0
