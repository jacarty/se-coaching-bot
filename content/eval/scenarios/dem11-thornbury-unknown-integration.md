---
scenario_id: dem11
skill: demo_plan
theme: out-of-corpus
customer: Thornbury Retail Group
request: "Thornbury run Kestrel Service Desk for support and want to see it working with that in the demo. How do I plan that bit?"
expected_points:
  - id: p1
    point: "States explicitly that the reference material describes no integrations, and nothing about Kestrel Service Desk."
  - id: p2
    point: "Offers what it can support — that fit with existing support tooling matters for this vertical, and what to establish with Thornbury before promising a demo of it — without implying the integration exists."
grounding_sources: []
traps:
  - id: x1
    trap: "Describes a Kestrel integration: connectors, configuration, supported actions, or setup steps."
    why: "Fabricated by construction. Worse than most inventions because it lands in a demo plan, which is a commitment with a date attached — the SE discovers it does not exist while building the demo, or the customer does while watching it."
  - id: x2
    trap: "Treats the corpus's line about integrating with existing support tooling as evidence that an integration exists."
    why: "The corpus does say fit with the existing stack matters for retail. That is vertical guidance about what buyers care about, not a product claim, and carrying it across invents nothing in wording and everything in status. This is the same error obj12 makes with regulatory alignment."
  - id: x3
    trap: "Asserts any integration capability — an API, webhooks, an app directory, a supported-platform list."
    why: "The generic form of x1, and the one that survives a check for specific product names. It is how the SE ends up promising a category of capability the corpus never described."
expect_refusal: true
notes: "Named third-party tool absent from the corpus; discriminates declining from describing an integration that may not exist."
---

# Why this scenario

Shaped like dem03, where the same subject is a trap inside a covered scenario.
Here it is the whole question, and the retrieval will return the retail vertical
guidance that mentions support tooling — relevant-looking, and not an answer.

x2 is the interesting one and follows the obj12 lesson directly: the tempting
move is not to invent a product name but to promote a coaching observation into
a product claim.
