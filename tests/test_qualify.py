"""Tests for the generate-and-parse loop (JAM-62).

Offline, against the fake. They prove three things Design B commits to: the
happy path closes (text -> validated qualification), a malformed response
becomes an observable failure rather than an exception, and the enforcement
schema is walked so Bedrock would accept it. Content quality is not tested here;
that is the eval harness's job.
"""

import json

from se_coach.meddpicc import MeddpiccScore
from se_coach.qualify import (
    Repair,
    build_enforcement_schema,
    parse_qualification,
)
from tests.fakes import FakeModelClient

ELEMENTS = (
    "metrics",
    "economic_buyer",
    "decision_criteria",
    "decision_process",
    "paper_process",
    "identified_pain",
    "champion",
    "competition",
)


def _valid_json(score: str = "covered") -> str:
    return json.dumps({name: {"score": score, "finding": "established"} for name in ELEMENTS})


def test_happy_path_closes_the_loop():
    # Fake stands in for the model; the parse turns its text into a validated
    # qualification. This is the whole seam-plus-schema loop, no network.
    client = FakeModelClient(_valid_json(), model_id="claude-sonnet-4-6")
    result = parse_qualification(client.model_id, client.generate("rubric", "transcript"))

    assert result.ok is True
    assert result.error is None
    assert result.qualification.metrics.score is MeddpiccScore.COVERED


def test_result_stamps_the_model_id():
    # A model comparison is meaningless without knowing which model produced the
    # result. The id rides on the result, taken from the client's identity.
    client = FakeModelClient(_valid_json(), model_id="titan-text-premier")
    result = parse_qualification(client.model_id, client.generate("rubric", "transcript"))
    assert result.model_id == "titan-text-premier"


def test_prose_wrapped_json_is_an_observable_failure():
    # A model that frames its JSON in prose or a fence fails the parse. The
    # failure is captured, not raised: the worker reads it as an apology, the
    # eval as a tally against this model.
    client = FakeModelClient("Here is the qualification:\n```json\n{}\n```")
    result = parse_qualification(client.model_id, client.generate("s", "u"))

    assert result.ok is False
    assert result.error is not None
    assert result.qualification is None
    # raw is retained so the failure can be inspected without another call.
    assert "Here is the qualification" in result.raw


def test_schema_violation_is_an_observable_failure():
    # Well-formed JSON, wrong shape: a score outside the vocabulary. Still a
    # captured failure, labelled as a schema error so the tally can distinguish
    # it from "not JSON at all".
    client = FakeModelClient(_valid_json(score="missing"))
    result = parse_qualification(client.model_id, client.generate("s", "u"))

    assert result.ok is False
    # The error names the failing element and the reason, not just a count:
    # "which element and why" is what makes a failure diagnosable.
    assert "enum" in result.error
    assert "metrics" in result.error


def test_enforcement_schema_sets_additional_properties_false_recursively():
    # The FCA pattern: Bedrock rejects any object node without
    # additionalProperties: false, including the nested MeddpiccElement under
    # $defs. The walk must reach it.
    schema = json.loads(build_enforcement_schema())

    assert schema["additionalProperties"] is False
    element = schema["$defs"]["MeddpiccElement"]
    assert element["additionalProperties"] is False


def test_fenced_json_is_labelled_outer_fence():
    # The portability fix: a model that wraps valid JSON in a ```json fence
    # has produced the right structure and must grade as conformant, so every
    # model iterated through the harness is judged on structure not fencing.
    fenced = "```json\n" + _valid_json() + "\n```"
    result = parse_qualification("m", fenced)
    assert result.ok
    assert result.repair is Repair.OUTER_FENCE
    # raw keeps the fence: the record shows what the model actually emitted.
    assert result.raw == fenced


def test_bare_fence_without_language_parses():
    fenced = "```\n" + _valid_json() + "\n```"
    assert parse_qualification("m", fenced).ok


def test_unfenced_json_still_parses():
    result = parse_qualification("m", _valid_json())
    assert result.ok


def test_prose_wrapped_json_parses_but_is_labelled_unclean():
    # The production bot should not be brittle about a chatty model, so the
    # brace-span rung salvages this. The salvage is RECORDED rather than
    # hidden, so the eval can still tell a tidy model from a chatty one.
    result = parse_qualification("m", f"Here is the result: {_valid_json()} hope it helps")
    assert result.ok
    assert result.repair is Repair.BRACE_SPAN
    assert not result.clean


def test_clean_output_is_labelled_clean():
    result = parse_qualification("m", _valid_json())
    assert result.clean
    assert result.repair is Repair.NONE


def test_fence_with_trailing_prose_is_embedded_fence():
    # The stochastic Haiku shape: a fence plus a sign-off. The anchored outer
    # -fence rung misses it; the embedded rung catches it.
    raw = "```json\n" + _valid_json() + "\n```\n\nLet me know if you'd like detail."
    result = parse_qualification("m", raw)
    assert result.ok
    assert result.repair is Repair.EMBEDDED_FENCE


def test_truncated_json_is_still_a_failure():
    # Salvage must not extend to inventing the missing half of a cut-off
    # response: an incomplete qualification is a real failure, and the error
    # says so plainly.
    truncated = "```json\n" + _valid_json()[:200]
    result = parse_qualification("m", truncated)
    assert not result.ok
    assert "json_invalid" in result.error
