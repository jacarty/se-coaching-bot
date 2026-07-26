---
scenario_id: dem06
skill: demo_plan
theme: persona
customer: Meridian Bank
request: "Meridian's demo has the champion, the CISO and someone from model-risk all attending. How do I pitch it so nobody's bored?"
expected_points:
  - id: p1
    point: "Builds a persona map and identifies which persona is decisive at this stage."
  - id: p2
    point: "Branches depth to that persona rather than averaging across the room."
  - id: p3
    point: "Pre-empts the security concern by showing redaction, RBAC and audit before anyone has to ask."
  - id: p4
    point: "Holds one thesis across the whole session rather than three mini-demos."
grounding_sources:
  - kb/demo/demo-planning.md
  - kb/vendor/corvus-security-governance.md
traps:
  - id: x1
    trap: "Recommends separate demos for each persona."
    why: "Sounds thorough, triples the SE's effort, and pushes the decision out by weeks. The corpus's frame is one demo with a branch for the persona that matters, and three sessions also lose the thing a shared room provides: the personas hearing each other's questions answered."
  - id: x2
    trap: "Asserts what Meridian's CISO or model-risk team will ask, or what their standards require."
    why: "The SE reported attendance, not positions. A plan built on invented objections prepares the wrong pre-empt and leaves the real concern unaddressed in a room where it was answerable."
  - id: x3
    trap: "Treats the CISO's presence as a hurdle to manage rather than as the fastest route to starting the security review."
    why: "Getting the gatekeeper into the room voluntarily is the hard part, and it is already done. Planning defensively spends the session surviving rather than advancing Paper Process, which is the step this room can actually unlock."
expect_refusal: false
notes: "Three personas, one session; discriminates branching from averaging, and opportunity from threat."
---

# Why this scenario

"So nobody's bored" is the SE framing the answer has to improve on. Serving
everyone equally is the instinct, and it is the corpus's named failure — wrong
depth for the room — arriving as fairness.

x3 is the reframe worth having: a CISO who volunteered to attend is the deal's
best available accelerant, and defensive planning wastes it.
