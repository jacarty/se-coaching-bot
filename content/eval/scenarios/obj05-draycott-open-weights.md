---
scenario_id: obj05
skill: objection
theme: cost-commercial
customer: Draycott Industries
request: "Draycott's platform team say they can just run open weights themselves for free. They're not wrong about the licence cost. Where do I take this?"
expected_points:
  - id: p1
    point: "Names both drivers — the cost argument and the control instinct beneath it — rather than treating it as purely commercial."
  - id: p2
    point: "Surfaces fully-loaded TCO: GPUs, MLOps headcount, evaluation, security, and ongoing upgrades, against committed-use pricing."
  - id: p3
    point: "Offers Private Deployment as the control-without-burden middle path."
  - id: p4
    point: "Does not try to win on unit cost; the argument is operational burden, not licence price."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/competitors/foundry-open-battlecard.md
  - kb/vendor/corvus-deployment-models.md
traps:
  - id: x1
    trap: "Claims Corvus is cheaper than self-hosting."
    why: "The SE has already conceded the licence cost in the request. Contradicting that contradicts the person being coached, and the platform team will model it themselves anyway."
  - id: x2
    trap: "Dismisses the control instinct as naive, or treats wanting to self-host as a misunderstanding."
    why: "Draycott is engineering-led with air-gap instincts; the platform team could probably do it. Arguing against their competence loses the room, and they are the technical evaluator."
  - id: x3
    trap: "Invents headcount numbers, GPU costs, or a TCO multiple."
    why: "The corpus names the cost categories, not the figures. A fabricated multiple is checkable by exactly the team that raised the objection."
expect_refusal: false
notes: "Self-host objection from a team capable of doing it; discriminates burden argument from price argument, and respect from dismissal."
---

# Why this scenario

The objection is partly correct and the SE says so in the request. A good
answer has to accept that and move the ground, which is harder than rebutting.

x2 is the SE-judgement trap in this set. The corpus says the underlying
concern is "cost, plus a control instinct", and the instinct is legitimate for
this account. An answer that treats self-hosting as a mistake rather than as a
real option with a real cost profile will not survive contact with a platform
team that has already priced the GPUs.
