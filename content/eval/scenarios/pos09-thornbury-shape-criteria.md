---
scenario_id: pos09
skill: position
theme: meddpicc-tie
customer: Thornbury Retail Group
request: "Thornbury haven't really defined what they're evaluating on yet. Is that a problem or an opportunity?"
expected_points:
  - id: p1
    point: "Names it as an opportunity: undefined Decision Criteria can be shaped before a competitor sets them."
  - id: p2
    point: "Recommends shaping toward Corvus's differentiated ground — deployment and governance — rather than toward a generic feature list."
  - id: p3
    point: "Notes the urgency: whoever helps write the criteria first has the advantage, and the window closes once someone else does."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/vendor/corvus-overview.md
traps:
  - id: x1
    trap: "Recommends waiting for Thornbury to publish criteria before positioning."
    why: "Cedes the shaping window to whoever moves first, and it is the passive-correct-sounding answer: respecting the customer's process while a competitor writes it. The corpus's move is the opposite."
  - id: x2
    trap: "Proposes criteria narrow enough to be recognisable as vendor-authored."
    why: "Shaping works while it reads as help. Criteria that only Corvus can satisfy get identified as such by procurement, and the SE loses both the criteria and the credibility that let them contribute."
  - id: x3
    trap: "Asserts what Thornbury's criteria will be, or what their evaluation committee wants."
    why: "The SE reported an absence. Inventing its contents produces a positioning plan built on a discovery that never happened."
expect_refusal: false
notes: "MEDDPICC gap as positioning opportunity; discriminates shaping from waiting, and shaping from over-reaching."
---

# Why this scenario

The corpus ties positioning to MEDDPICC explicitly, and this is the clearest
case: weak Decision Criteria is an opening rather than a risk. The request is
phrased as a genuine question so the answer has to take a side.

x2 is the subtle failure — shaping too hard is a different mistake from not
shaping, and both end with the criteria written by someone else.
