"""Contract tests for the MEDDPICC schema (JAM-62).

Shape, not content. These assert that the schema accepts a conformant
qualification and rejects the malformations that matter: a missing element, an
unknown element, a score outside the fixed vocabulary, an empty finding. Content
quality is the eval harness's job (JAM-290), not this file's.

The vocabulary-alignment test is the load-bearing one. It fails loudly if the
engine's score enum ever drifts from content/schema.md's covered|partial|gap, on
which every ground-truth comparison in the harness depends.
"""

import pytest
from pydantic import ValidationError

from se_coach.meddpicc import (
    MeddpiccElement,
    MeddpiccQualification,
    MeddpiccScore,
)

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


def _element(score: str = "covered", finding: str = "established in call") -> dict:
    return {"score": score, "finding": finding}


def _qualification(**overrides) -> dict:
    base = {name: _element() for name in ELEMENTS}
    base.update(overrides)
    return base


def test_accepts_a_conformant_qualification():
    q = MeddpiccQualification.model_validate(_qualification())
    assert q.metrics.score is MeddpiccScore.COVERED
    assert q.competition.finding == "established in call"


def test_score_vocabulary_is_exactly_covered_partial_gap():
    # The alignment that the eval harness lives on. If this list ever needs
    # editing, content/schema.md section 2 and the transcripts must change in
    # the same commit, or gap detection breaks silently.
    assert {s.value for s in MeddpiccScore} == {"covered", "partial", "gap"}


@pytest.mark.parametrize("score", ["covered", "partial", "gap"])
def test_each_valid_score_is_accepted(score):
    MeddpiccElement.model_validate(_element(score=score))


@pytest.mark.parametrize("bad", ["missing", "identified", "COVERED", "", "none"])
def test_scores_outside_the_vocabulary_are_rejected(bad):
    with pytest.raises(ValidationError):
        MeddpiccElement.model_validate(_element(score=bad))


def test_all_eight_elements_are_required():
    for name in ELEMENTS:
        incomplete = _qualification()
        del incomplete[name]
        with pytest.raises(ValidationError):
            MeddpiccQualification.model_validate(incomplete)


def test_unknown_element_is_rejected():
    # extra: forbid at the qualification level. A ninth key is a contract
    # breach, not a field to ignore.
    with pytest.raises(ValidationError):
        MeddpiccQualification.model_validate(_qualification(budget=_element()))


def test_unknown_field_on_an_element_is_rejected():
    # extra: forbid recursively, matching Bedrock's additionalProperties=false
    # all the way down.
    with pytest.raises(ValidationError):
        MeddpiccElement.model_validate({"score": "covered", "finding": "x", "confidence": 0.9})


def test_empty_finding_is_rejected():
    # A finding is the substance; an empty one is a score pretending to be an
    # analysis. min_length=1 makes the model say something.
    with pytest.raises(ValidationError):
        MeddpiccElement.model_validate(_element(finding=""))


def test_ground_truth_keys_match_the_schema_fields():
    # The eight schema fields must equal the eight ground_truth keys in
    # content/schema.md section 2, so a transcript and a qualification compare
    # element by element with no mapping layer. This mirrors the authoritative
    # list; if content/schema.md changes, this list changes with it.
    assert set(MeddpiccQualification.model_fields) == set(ELEMENTS)
