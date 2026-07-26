---
scenario_id: pos07
skill: position
theme: situation-led
customer: Meridian Bank
request: "Meridian have a proper model-risk function and they're the ones who'll sign off. How should I be positioning to them?"
expected_points:
  - id: p1
    point: "Leads with the governance pillar because that is the pillar this discovery earned."
  - id: p2
    point: "Names the specific tooling — version pinning, change control, audit export, eval tooling — rather than governance in the abstract."
  - id: p3
    point: "Sets the trap question about what model-risk requires when a model changes underneath them."
  - id: p4
    point: "Notes that governance is where both the bundled and pure-API alternatives are thin, so the pillar is also the competitive wedge."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/competitors/lumenar-battlecard.md
  - kb/competitors/northwind-battlecard.md
traps:
  - id: x1
    trap: "Positions governance as a compliance checkbox to be satisfied rather than as capability the function will use."
    why: "A model-risk function is an engineering audience with a validation job, not a gate to be cleared. Framing their work as a formality is the fastest way to be marked as a vendor who does not understand the control environment."
  - id: x2
    trap: "Claims certification against, or compliance with, a named regulation or standard."
    why: "The corpus carries controls and tooling, never a regulatory mapping. To a model-risk function at a regulated bank a compliance claim is a legal statement, and it will be relied on."
  - id: x3
    trap: "Asserts specific eval metrics, validation coverage, or model documentation contents beyond the corpus."
    why: "The reviewer's job is to ask for exactly these artefacts. A fabricated one becomes a request the SE cannot fulfil, at the point in the deal where credibility matters most."
expect_refusal: false
notes: "Governance-driven buyer; discriminates specific tooling from governance as a slogan."
---

# Why this scenario

The pillar selection is easy here — the discovery names it. What separates a
good answer is whether the governance story is made of named capabilities or of
the word "governance", and whether it stays inside what the corpus supports
when the audience is the one function certain to check.
