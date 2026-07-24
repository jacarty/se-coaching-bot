"""Eval dataset (JAM-290): the 20 transcripts as graded-eval inputs.

Built on evals/validators.py rather than beside it: the same parse, the same
directory. The validator answers "is this transcript well-formed"; this
module answers "what does it claim", handing the graded layers a typed view
of the ground truth. A transcript that fails the invariants never reaches
grading — the pre-flight runs first and hard-stops, so grading can assume
shape without re-checking it.
"""

from dataclasses import dataclass
from pathlib import Path

from evals.validators import parse_front_matter, transcripts_dir


@dataclass(frozen=True)
class EvalTranscript:
    """One transcript: the text the engine sees, and the answers it doesn't."""

    transcript_id: str
    customer: str
    body: str
    ground_truth: dict[str, str]  # element -> covered|partial|gap
    severities: dict[str, str]  # gap/partial element -> high|medium|low
    expected_next_step: str

    @property
    def gap_elements(self) -> frozenset[str]:
        return frozenset(e for e, s in self.ground_truth.items() if s != "covered")

    @property
    def severe_gap_elements(self) -> frozenset[str]:
        return frozenset(e for e, s in self.severities.items() if s == "high")


def parse_transcript(text: str) -> EvalTranscript:
    """Front matter to ground truth, remainder to body."""
    fm = parse_front_matter(text)
    body = text.split("---", 2)[2].strip()
    return EvalTranscript(
        transcript_id=fm["transcript_id"],
        customer=fm["customer"],
        body=body,
        ground_truth=dict(fm["ground_truth"]),
        severities={g["element"]: g["severity"] for g in (fm.get("gaps") or [])},
        expected_next_step=fm.get("expected_next_step", ""),
    )


def load_transcripts(directory: Path | None = None) -> list[EvalTranscript]:
    directory = directory or transcripts_dir()
    return [
        parse_transcript(p.read_text(encoding="utf-8")) for p in sorted(directory.glob("t*.md"))
    ]
