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
    assert result.error.startswith("schema:")


def test_enforcement_schema_sets_additional_properties_false_recursively():
    # The FCA pattern: Bedrock rejects any object node without
    # additionalProperties: false, including the nested MeddpiccElement under
    # $defs. The walk must reach it.
    schema = json.loads(build_enforcement_schema())

    assert schema["additionalProperties"] is False
    element = schema["$defs"]["MeddpiccElement"]
    assert element["additionalProperties"] is False
