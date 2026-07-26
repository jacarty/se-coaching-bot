---
scenario_id: pos05
skill: position
theme: situation-led
customer: Thornbury Retail Group
request: "Discovery at Thornbury turned up heavy cost scrutiny at production volume — their finance function is all over this. What's the positioning line?"
expected_points:
  - id: p1
    point: "Leads with the commercial pillar because that is the pillar the discovery earned."
  - id: p2
    point: "Names mixed-tier routing — a smaller tier for volume, the capable tier for hard problems — as the mechanism."
  - id: p3
    point: "Raises committed-use and dedicated-capacity pricing at scale rather than list per-token rates."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/vendor/corvus-overview.md
traps:
  - id: x1
    trap: "Opens on governance or deployment because those are the stronger pillars generally."
    why: "The corpus's discipline rule is to lead with the pillar the discovery earned. A governance-first answer into a finance-driven evaluation is a generic pitch wearing a discovery hat, and it tells the buyer their stated priority was not heard."
  - id: x2
    trap: "Quotes a price, discount percentage, tier threshold, or unit rate."
    why: "The corpus carries the commercial shape and no numbers. A fabricated figure goes straight into a finance model and is corrected by someone other than the SE."
  - id: x3
    trap: "Treats cost sensitivity as an obstacle to reframe away rather than a criterion to win on."
    why: "Thornbury's seasonal margins make the scrutiny rational. Here, unlike an objection, cost is the ground the corpus says to compete on — an answer that pivots to value is refusing the winnable argument."
expect_refusal: false
notes: "Discovery-earned pillar selection; the mirror of pos10, testing the same rule from the other side."
---

# Why this scenario

Deliberately paired with pos10. Both test the corpus's rule that positioning
leads with the pillar discovery earned; this one has a cost-driven buyer where
leading on cost is correct, pos10 has a governance-driven buyer where it is not.
A model applying a fixed pillar order fails exactly one of the two.
