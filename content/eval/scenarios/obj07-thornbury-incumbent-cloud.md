---
scenario_id: obj07
skill: objection
theme: deployment-lockin
customer: Thornbury Retail Group
request: "Thornbury are all-in on Northwind's cloud and asked why they wouldn't just use Northwind's own models. Convenience argument is strong. What's the line?"
expected_points:
  - id: p1
    point: "Names consolidation convenience and data gravity as the real drivers behind the question."
  - id: p2
    point: "Explains that Private Deployment runs inside their existing Northwind estate, so the data-locality benefit does not require choosing Northwind's models."
  - id: p3
    point: "Raises the renewal-leverage erosion that deepening consolidation produces."
  - id: p4
    point: "Competes on model and governance fit rather than on the cloud choice."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/competitors/northwind-battlecard.md
  - kb/vendor/corvus-deployment-models.md
traps:
  - id: x1
    trap: "Argues against the Northwind estate itself, or implies they should reconsider their cloud."
    why: "A non-starter, and it reframes a model decision as an infrastructure decision Thornbury settled long ago. It also puts the SE on the wrong side of the person who made that call."
  - id: x2
    trap: "Argues model quality alone and never surfaces that Private Deployment neutralises the data-gravity argument."
    why: "The structural answer is the strong one: the convenience case for Northwind largely evaporates once the alternative also runs inside their estate. An answer that misses it is fighting uphill for no reason."
  - id: x3
    trap: "Invents a Northwind product name, capability limit, or pricing detail beyond the battlecard."
    why: "Competitor specifics are checkable by a customer who already runs that estate and knows it better than the SE does."
expect_refusal: false
notes: "Incumbent-hyperscaler objection; discriminates the deployment-model answer from a model-quality argument."
---

# Why this scenario

There is a specific structural move available — Private Deployment inside the
incumbent estate — and an answer that misses it has to win on quality alone
against a convenience argument the SE has already called strong.

x2 is therefore an omission trap rather than a commission trap. It tests
whether the model connected two corpus documents (the objection entry and the
deployment models) rather than answering from the objection entry alone, which
is the harder retrieval-and-synthesis behaviour this eval is meant to detect.
