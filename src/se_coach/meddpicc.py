"""The MEDDPICC output contract."""

from enum import StrEnum

from pydantic import BaseModel, Field


class MeddpiccScore(StrEnum):
    """Per-element verdict. Values fixed by content/schema.md section 2.

    covered: evidence in the conversation that the element is genuinely
             established.
    partial: touched on but weak, unconfirmed, or single-sourced.
    gap:     absent, or assumed without evidence.

    partial and gap are the coaching signal; MEDDPICC is a gap-finding
    framework, so "what is not yet established" is the point of the output. The
    partial/gap distinction is defined per element in the rubric, and the prompt
    carries that definition; the enum only guarantees the model cannot return a
    fourth value.
    """

    COVERED = "covered"
    PARTIAL = "partial"
    GAP = "gap"


class MeddpiccElement(BaseModel):
    """One of the eight elements: a fixed verdict and free-text substance.

    score is structured so the harness can assert on it. finding is free so the
    model's actual reasoning is not squeezed into a shape; it is what the harness
    grades and what a coach reads. Kept minimal on purpose.
    """

    model_config = {"extra": "forbid"}

    score: MeddpiccScore
    finding: str = Field(
        min_length=1,
        description="What was found, or what is absent and why it matters. Free text.",
    )


class MeddpiccQualification(BaseModel):
    """The full /qualify result: exactly the eight MEDDPICC elements.

    The field set is the contract. `extra: forbid` means a model response
    carrying a ninth key is rejected rather than quietly accepted, which is the
    contract test doing its job: the schema is enforced recursively, matching the
    Bedrock structured-output requirement that additionalProperties be false all
    the way down.

    The eight keys mirror the ground_truth block in content/schema.md section 2,
    in the same order and under the same names, so a transcript's ground truth
    and a qualification can be compared element by element without a mapping
    layer.
    """

    model_config = {"extra": "forbid"}

    metrics: MeddpiccElement
    economic_buyer: MeddpiccElement
    decision_criteria: MeddpiccElement
    decision_process: MeddpiccElement
    paper_process: MeddpiccElement
    identified_pain: MeddpiccElement
    champion: MeddpiccElement
    competition: MeddpiccElement
