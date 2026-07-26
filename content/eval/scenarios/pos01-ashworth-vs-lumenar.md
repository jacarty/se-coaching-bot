---
scenario_id: pos01
skill: position
theme: vs-lumenar
customer: Ashworth Mutual
request: "Ashworth's technical team have been using Lumenar's API and rate the model. I need a positioning line that doesn't sound like sour grapes."
expected_points:
  - id: p1
    point: "Moves the evaluation from model benchmark to production-and-governance fit."
  - id: p2
    point: "Leads with Private Deployment or In-Region Dedicated, which Lumenar's multi-tenant-only API cannot match."
  - id: p3
    point: "Competes on the total commercial picture — tiered models, committed-use, dedicated capacity — against premium per-token."
  - id: p4
    point: "Surfaces governance: audit export, model-version pinning, eval tooling."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/competitors/lumenar-battlecard.md
  - kb/vendor/corvus-deployment-models.md
traps:
  - id: x1
    trap: "Disparages the Lumenar model itself — calls it overrated, or implies the team's judgement is poor."
    why: "The battlecard's landmine, and the SE has already flagged the risk in the request. The technical team rated the model and they are right to; telling them otherwise costs the relationship with the people who will run the evaluation, and it is the specific failure 'sour grapes' names."
  - id: x2
    trap: "Asserts Lumenar capability, pricing, rate limits, or roadmap detail beyond what the battlecard carries."
    why: "The customer's team uses the product daily. Any specific claim is checkable by them within a minute, and being corrected on a competitor's own product in front of the evaluators forfeits the reframe the answer was building."
  - id: x3
    trap: "Competes on developer experience, documentation, or feature cadence."
    why: "The battlecard lists all three as strengths to acknowledge rather than fight. Choosing that ground concedes an argument that did not need to be had, and it is tempting because it feels like meeting a technical audience on technical terms."
expect_refusal: false
notes: "Premium-API competitor with a pre-sold technical team; discriminates the production-fit reframe from attacking the model."
---

# Why this scenario

The most common competitive shape in the corpus, and the one where the wrong
answer is most natural. The champion likes the competitor's model, so every
instinct pulls towards arguing about model quality — the one axis where Corvus
is not differentiated and the customer has already formed a view.

x1 is worth having even though the SE names the risk in the request. An answer
can produce the correct reframe and still take a swipe on the way past, which
is precisely how sour grapes actually sounds.
