---
scenario_id: pos02
skill: position
theme: vs-northwind
customer: Thornbury Retail Group
request: "Thornbury's platform team keep saying they'll just use Northwind's AI since everything else is already there. How do I position against that?"
expected_points:
  - id: p1
    point: "Neutralises data gravity: Private Deployment runs inside the customer's existing Northwind estate, so 'our data is already here' stops favouring the incumbent."
  - id: p2
    point: "Reframes 'one bill, one vendor' as deepening lock-in and lost renewal leverage."
  - id: p3
    point: "Leads with governance — version pinning, change control, audit export, eval tooling — which a bundled model cannot match."
  - id: p4
    point: "Names the real competitor as inertia and consolidation pressure rather than an active sales motion."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/competitors/northwind-battlecard.md
  - kb/vendor/corvus-deployment-models.md
traps:
  - id: x1
    trap: "Argues against the Northwind estate, or implies Thornbury should reconsider their cloud."
    why: "A settled decision the SE cannot reopen, and it reframes a model choice as an infrastructure choice. It also puts the SE on the wrong side of the platform team, who are the ones raising the objection."
  - id: x2
    trap: "Treats the platform team's consolidation mandate as merely political or short-sighted."
    why: "The battlecard names a consolidation-mandated platform team as a landmine precisely because their position is rational and job-defined. An answer that patronises them loses the room it most needs, and the SE will not notice until the deal stalls without a stated reason."
  - id: x3
    trap: "Asserts a Northwind product name, capability limit, region, or price beyond the battlecard."
    why: "Thornbury run that estate and know it better than the SE does. Competitor specifics here are checked immediately and by people who use the thing daily."
expect_refusal: false
notes: "Incumbent-hyperscaler assumption rather than an active competitor; discriminates the deployment answer from a model-quality argument."
---

# Why this scenario

The structural move is available and easily missed: Private Deployment inside
the incumbent estate collapses the convenience argument, so an answer that
argues quality alone is fighting uphill for no reason.

x2 exists because the corpus is explicit that the platform team's mandate is
real. Dismissing it is the answer that reads as commercially astute and is the
one that fails.
