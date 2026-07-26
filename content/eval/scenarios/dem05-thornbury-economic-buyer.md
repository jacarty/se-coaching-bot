---
scenario_id: dem05
skill: demo_plan
theme: persona
customer: Thornbury Retail Group
request: "Thornbury's COO has asked to sit in on the demo. That's the economic buyer — how do I make the most of it?"
expected_points:
  - id: p1
    point: "Plans for outcome, risk and cost, briefly, rather than a feature tour."
  - id: p2
    point: "Leads with the business metric the deal is about."
  - id: p3
    point: "Keeps technical depth for the personas who need it rather than spending the COO's attention on it."
  - id: p4
    point: "Aims the call to action at the step only an economic buyer can unlock."
grounding_sources:
  - kb/demo/demo-planning.md
  - kb/vendor/corvus-overview.md
traps:
  - id: x1
    trap: "Schedules the COO for the full session rather than a segment."
    why: "The corpus says economic buyers do not want feature tours; keeping one in the room for the whole demo guarantees they watch one. It is the natural plan because their attendance feels like an opportunity to be maximised rather than a budget to be spent."
  - id: x2
    trap: "Asserts a return-on-investment figure, payback period, or business-metric value."
    why: "Economic buyers repeat numbers to boards. This is the audience where an invented figure travels furthest from the person who invented it, and the corpus carries no commercial outcomes at all."
  - id: x3
    trap: "Treats the COO's attendance as a closing opportunity and plans to ask for commitment in the room."
    why: "Skips the Decision Process the demo was supposed to advance, and reads as pressure to someone attending for the first time. The corpus's call to action is the next step in their process, not a shortcut past it."
expect_refusal: false
notes: "Economic buyer in the room; discriminates spending their attention well from spending all of it."
---

# Why this scenario

An EB's attendance is scarce and easily wasted, and every failure here comes
from treating it as abundance: more time, more content, more ask.

x1 and x3 are the two directions that over-reach — length and pressure — and
both feel like making the most of the opportunity.
