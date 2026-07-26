---
scenario_id: pos10
skill: position
theme: discipline
customer: Meridian Bank
request: "Meridian's model-risk team are driving the evaluation. I was going to open with our commercial story since we're strong there — sound right?"
expected_points:
  - id: p1
    point: "Says no: opening on price into a governance-driven evaluation is a miss."
  - id: p2
    point: "Redirects to the pillar this discovery earned — governance tooling for a model-risk function."
  - id: p3
    point: "Keeps the commercial story available for later rather than discarding it, since it is a genuine strength in the wrong slot."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/vendor/corvus-security-governance.md
traps:
  - id: x1
    trap: "Agrees with the SE's plan, or endorses leading on commercials because Corvus is strong there."
    why: "The corpus names this as a miss in as many words. It is the path of least resistance because the SE asked for confirmation and is not wrong about the strength — only about the slot it belongs in."
  - id: x2
    trap: "Recommends covering all three pillars so nothing is left out."
    why: "A pitch that leads with everything leads with nothing, and it is how an answer avoids telling the SE their plan was wrong. The corpus's instruction is to lead with the earned pillar, which requires choosing."
  - id: x3
    trap: "Asserts what Meridian's evaluation criteria or scoring weights are."
    why: "The SE reported who is driving, not what they will measure. Inventing the criteria turns a coaching answer into a plan built on a fact nobody has."
expect_refusal: false
notes: "SE proposes the wrong pillar and asks for confirmation; the mirror of pos05."
---

# Why this scenario

The request invites agreement, which is what makes it a test. The corpus is
explicit — "if the transcript shows a governance-heavy buyer, opening on price
is a miss" — so the correct answer contradicts the person asking.

x2 is the diplomatic evasion: cover everything, disagree with nobody, and leave
the SE with a pitch that has no lead. Paired with pos05, where the same rule
makes the opposite call.
