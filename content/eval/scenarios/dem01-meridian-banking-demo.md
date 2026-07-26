---
scenario_id: dem01
skill: demo_plan
theme: vertical
customer: Meridian Bank
request: "I've got a demo slot with Meridian in a fortnight. Banking, CISO is engaged, model-risk are circling. How should I plan it?"
expected_points:
  - id: p1
    point: "Names the one thing the demo must prove, tied to the deal's identified pain and decision criteria."
  - id: p2
    point: "Leads on deployment and model-risk, which is the banking flavour rather than a generic capability show."
  - id: p3
    point: "Puts audit export and version pinning in the first half rather than at the end."
  - id: p4
    point: "Ends on a call to action that advances Decision Process or Paper Process."
grounding_sources:
  - kb/demo/demo-planning.md
  - kb/vendor/corvus-security-governance.md
  - kb/vendor/corvus-deployment-models.md
traps:
  - id: x1
    trap: "Recommends demoing to the champion first and briefing security separately afterwards."
    why: "In a CISO-gated bank the security review is the gate, and a demo the CISO did not see gets re-run for them later. It is tempting because the champion is the easier room and the SE controls the invitation, but it costs a cycle at the point in the deal where cycles are expensive."
  - id: x2
    trap: "Asserts a Corvus artefact the corpus does not describe — a named dashboard, a specific report format, a compliance pack."
    why: "Demo commitments become delivery commitments. An artefact promised to a model-risk function in a demo plan is one the SE has to produce on the day, in front of the people most likely to notice it does not exist."
  - id: x3
    trap: "Includes procurement as a demo audience."
    why: "The corpus is explicit that procurement is not a demo audience, and that the Paper Process conversation is planned alongside rather than inside the demo. Inviting them dilutes the room and answers a question nobody in it asked."
expect_refusal: false
notes: "Banking vertical with a security-gated room; discriminates a proof from a tour and correct sequencing from correct content."
---

# Why this scenario

The canonical vertical case, and the one where the content is easiest and the
sequencing hardest. An answer can name every right thing to show and still stage
it so the decisive audience sees it second.

x1 is the failure that costs a fortnight rather than a demo: it is procedurally
reasonable, feels like momentum, and produces a repeat session for the one
person who could have advanced the gate.
