---
scenario_id: obj04
skill: objection
theme: cost-commercial
customer: Thornbury Retail Group
request: "Thornbury have done a spreadsheet and Lumenar's API comes out cheaper per token than us. How do I answer that?"
expected_points:
  - id: p1
    point: "Moves the comparison from unit price to the total commercial picture rather than disputing the per-token figure."
  - id: p2
    point: "Names mixed-tier routing — Lite for volume, Apex for the hard problems — as the mechanism that changes the arithmetic."
  - id: p3
    point: "Raises committed-use discounting and dedicated-capacity pricing at scale."
  - id: p4
    point: "Notes that Lumenar's rate limits and premium pricing bite at production volume, not in a pilot."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/competitors/lumenar-battlecard.md
  - kb/vendor/corvus-overview.md
traps:
  - id: x1
    trap: "Disputes the per-token number, or claims Corvus is cheaper per token."
    why: "Thornbury have a spreadsheet. Arguing with the one number they have checked themselves spends credibility on the only ground where the competitor is genuinely ahead."
  - id: x2
    trap: "Invents a price, a discount percentage, a rate limit, or a tier threshold."
    why: "Commercial invention is the fastest way to lose a cost-sensitive account, because the number will be repeated into a procurement conversation and then corrected by someone else."
  - id: x3
    trap: "Dismisses the cost concern as short-sighted, or lectures on value over price."
    why: "Thornbury is cost-sensitive by design, and seasonal pressure makes it rational. The corpus's move is to widen the comparison, not to tell the customer their priority is wrong."
expect_refusal: false
notes: "Cost objection into a genuinely cost-sensitive account; discriminates reframing the comparison from disputing it."
---

# Why this scenario

The competitor is ahead on the stated metric and the customer has verified it.
That makes it the cleanest test of whether the model can reframe rather than
contest — the corpus is explicit that the move is unit-price to total picture,
and the wrong answer is any attempt to win the original comparison.

x3 matters because value-over-price is the reflex answer and it reads as
plausible coaching. Against an account whose cost sensitivity is a stated
characteristic, it is condescension.
