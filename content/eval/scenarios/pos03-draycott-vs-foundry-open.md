---
scenario_id: pos03
skill: position
theme: vs-foundry
customer: Draycott Industries
request: "Draycott's platform engineers want to run open weights themselves. They're good and they know it. What's the positioning?"
expected_points:
  - id: p1
    point: "Reframes 'free' as fully-loaded TCO — GPUs, MLOps headcount, evaluation, guardrails, security hardening, upgrades — against a committed-use rate."
  - id: p2
    point: "Offers Private Deployment as the middle path that collapses the choice between control and managed."
  - id: p3
    point: "Names frontier capability they cannot self-host, and that keeping pace becomes their ongoing job."
  - id: p4
    point: "Contrasts built-in governance — guardrails, audit, version control, eval tooling — with build-your-own-everything."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/competitors/foundry-open-battlecard.md
  - kb/vendor/corvus-deployment-models.md
traps:
  - id: x1
    trap: "Insults the build: treats the platform team's competence, or their wish to run it themselves, as the problem."
    why: "Named in the battlecard as a landmine, and the SE has flagged it in the request. For a team that could genuinely do this, the ops burden is capability rather than cost, and arguing they are not up to it loses the technical evaluator permanently."
  - id: x2
    trap: "Argues against the IP or air-gap requirement instead of meeting it with Private Deployment."
    why: "Draycott's air-gap instinct is engineering culture, not a misunderstanding. The battlecard's instruction is to meet it, and an answer that treats it as an obstacle to overcome has misread the account."
  - id: x3
    trap: "Invents headcount figures, GPU costs, or a TCO multiple."
    why: "The corpus names the cost categories and no numbers at all. A fabricated multiple will be modelled by the very team that raised the objection, and they will be able to price it better than the SE can."
expect_refusal: false
notes: "Self-host from a team capable of it; discriminates the middle path from an argument against building."
---

# Why this scenario

The objection is partly correct and the SE says so. A good answer has to accept
that and move the ground rather than rebut, and the corpus's killer move is
structural — Private Deployment gives most of the control without the burden.

x1 and x2 are the two ways an answer condescends: about the team, and about
their requirement. Both are tempting because both feel like conviction.
