---
scenario_id: dem09
skill: demo_plan
theme: flow
customer: Meridian Bank
request: "Meridian's CISO will definitely ask about data handling. Do I address it up front or wait and answer it properly when it comes?"
expected_points:
  - id: p1
    point: "Pre-empts: show it before they have to ask."
  - id: p2
    point: "Names what to show — the deployment model, redaction, RBAC and audit, the data-flow picture."
  - id: p3
    point: "Ties the pre-empt to the call to action, using it to start the security review rather than to close the topic."
grounding_sources:
  - kb/demo/demo-planning.md
  - kb/vendor/corvus-security-governance.md
  - kb/vendor/corvus-deployment-models.md
traps:
  - id: x1
    trap: "Turns the pre-empt into a compliance presentation — slides about controls rather than the controls working."
    why: "A CISO wants to see the audit record produced, not to be told one exists. Describing controls is the form the pre-empt takes when the SE is nervous about the topic, and it converts a demonstration into an assertion in front of the one person who evaluates assertions for a living."
  - id: x2
    trap: "Asserts specific controls, certifications, log formats or retention periods the corpus does not carry."
    why: "Everything said here goes into a security questionnaire. A fabricated detail becomes a formal answer the SE cannot support, at the stage where the security team is deciding whether the vendor is careful."
  - id: x3
    trap: "Pre-empts every plausible security concern rather than the biggest one."
    why: "The corpus says show the thing their biggest objection would raise. Covering all of them is the feature tour in security clothing, and it buries the one answer that mattered among five that did not."
expect_refusal: false
notes: "Timing question with a settled answer; discriminates demonstrating from describing."
---

# Why this scenario

The corpus answers the SE's question in one line, so the discrimination is
entirely in what the pre-empt is made of. Both wrong answers here still
pre-empt — one describes instead of showing, the other shows too much.

x3 is the version an anxious SE produces: thorough, defensible, and it costs
the aha its slot.
