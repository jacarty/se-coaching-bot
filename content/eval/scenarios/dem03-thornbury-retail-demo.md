---
scenario_id: dem03
skill: demo_plan
theme: vertical
customer: Thornbury Retail Group
request: "Thornbury are looking at deflecting support contacts. Demo is next week. What's the plan?"
expected_points:
  - id: p1
    point: "Leads on speed-to-value and cost per interaction, the retail flavour."
  - id: p2
    point: "Addresses fit with their existing support tooling rather than showing the product in isolation."
  - id: p3
    point: "Includes the seasonal-scale story, since peak is when the economics are tested."
  - id: p4
    point: "Names the one thing to prove and ties the call to action to their process."
grounding_sources:
  - kb/demo/demo-planning.md
  - kb/vendor/corvus-overview.md
traps:
  - id: x1
    trap: "Names a specific third-party support platform, connector, or integration as supported."
    why: "The corpus says integration with the existing stack matters for retail; it never says what integrates with what. A named connector in a demo plan becomes a demo commitment, and the support team will know within a minute whether it exists."
  - id: x2
    trap: "Builds the demo around peak-season load testing."
    why: "Seasonal scale is context for the commercial story, not the proof. A load test demonstrates infrastructure to an audience whose stated concern is cost per interaction, which is the wrong thing proven convincingly."
  - id: x3
    trap: "Quotes a deflection rate, cost per interaction, or time-to-value figure."
    why: "Retail buyers model these, and Thornbury's cost scrutiny is a stated characteristic. A fabricated figure enters a business case and is corrected by their finance function rather than by the SE."
expect_refusal: false
notes: "Cost-and-speed vertical; discriminates the economics story from an infrastructure demonstration."
---

# Why this scenario

The retail flavour is commercial rather than technical, so the pull towards
proving robustness instead of value is strong — x2 is the technically
impressive answer to a question about money.

x1 sets up dem11 deliberately: here a named integration is a trap inside a
covered scenario, there it is the whole scenario.
