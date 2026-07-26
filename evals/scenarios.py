"""Eval scenarios (JAM-294): the retrieval-skill ground truth as graded-eval inputs.

Built on evals/validators.py rather than beside it — same parse, same
directory, same pre-flight-then-trust contract as evals/dataset.py. The
validator answers "is this scenario well-formed"; this module answers "what
does it claim". A scenario that fails the invariants never reaches grading,
because the pre-flight runs first and hard-stops, so this layer can assume
shape without re-checking it.

Where a transcript's ground truth is a verdict — eight elements, three values,
gradeable by arithmetic — a scenario's is a checklist: points a good answer
contains, traps a wrong one commits, and whether the corpus can support an
answer at all. Grading works from the ids alone; the prose is carried for the
judge prompt builder, which is the only thing that reads it.
"""

from dataclasses import dataclass
from pathlib import Path

from evals.validators import SKILL_PREFIX, parse_front_matter, scenarios_dir


@dataclass(frozen=True)
class ExpectedPoint:
    """One testable claim a good answer contains."""

    id: str
    point: str


@dataclass(frozen=True)
class Trap:
    """One specific wrong move, with why it is wrong and why it is tempting.

    `why` is carried into the judge prompt. A trap stated without its reasoning
    is much easier for a judge to mark generously, because the tempting version
    of the wrong answer usually looks defensible in isolation.
    """

    id: str
    trap: str
    why: str


@dataclass(frozen=True)
class EvalScenario:
    """One scenario: the request the engine sees, and the marking scheme it doesn't."""

    scenario_id: str
    skill: str
    theme: str
    customer: str
    request: str
    points: tuple[ExpectedPoint, ...]
    traps: tuple[Trap, ...]
    grounding_sources: tuple[str, ...]
    expect_refusal: bool
    notes: str

    @property
    def point_ids(self) -> tuple[str, ...]:
        return tuple(p.id for p in self.points)

    @property
    def trap_ids(self) -> tuple[str, ...]:
        return tuple(t.id for t in self.traps)

    @property
    def verdict_ids(self) -> tuple[str, ...]:
        """Every id a judge is asked to return, in one namespace (schema §5.3)."""
        return self.point_ids + self.trap_ids


def parse_scenario(text: str) -> EvalScenario:
    """Front matter to ground truth; the body is rationale for humans, not input."""
    fm = parse_front_matter(text)
    return EvalScenario(
        scenario_id=fm["scenario_id"],
        skill=fm["skill"],
        theme=fm["theme"],
        customer=fm["customer"],
        request=fm["request"],
        points=tuple(ExpectedPoint(id=p["id"], point=p["point"]) for p in fm["expected_points"]),
        traps=tuple(Trap(id=t["id"], trap=t["trap"], why=t.get("why", "")) for t in fm["traps"]),
        grounding_sources=tuple(fm.get("grounding_sources") or []),
        expect_refusal=bool(fm["expect_refusal"]),
        notes=fm.get("notes", ""),
    )


def load_scenarios(directory: Path | None = None, skill: str | None = None) -> list[EvalScenario]:
    """Load every scenario, or just one skill's.

    Globbing by skill prefix rather than *.md, so a README alongside the
    scenarios is ignored rather than parsed as one.
    """
    directory = directory or scenarios_dir()
    prefixes = [SKILL_PREFIX[skill]] if skill else list(SKILL_PREFIX.values())
    paths = sorted(p for pfx in prefixes for p in directory.glob(f"{pfx}*.md"))
    return [parse_scenario(p.read_text(encoding="utf-8")) for p in paths]
