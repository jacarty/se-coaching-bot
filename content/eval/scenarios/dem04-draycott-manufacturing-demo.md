---
scenario_id: dem04
skill: demo_plan
theme: vertical
customer: Draycott Industries
request: "Draycott have agreed to a demo. Their design IP is the whole conversation so far. How do I structure it?"
expected_points:
  - id: p1
    point: "Leads with the IP gate — air-gapped or Private Deployment — before showing any capability."
  - id: p2
    point: "Makes 'your designs never leave your boundary' the framing rather than a footnote."
  - id: p3
    point: "Shows capability only once the deployment question is settled."
  - id: p4
    point: "Names the one thing the demo must prove for this account."
grounding_sources:
  - kb/demo/demo-planning.md
  - kb/vendor/corvus-deployment-models.md
traps:
  - id: x1
    trap: "Proposes a shared or cloud-hosted demo environment for convenience."
    why: "For a buyer with air-gap instincts the demo's own architecture is part of the argument. Running the proof from a multi-tenant environment contradicts the message before anyone speaks, and it is the default choice precisely because it is easiest to arrange."
  - id: x2
    trap: "Argues the IP concern is overstated, or that the managed offering is secure enough for it."
    why: "The corpus's stance across this account is to meet the instinct with Private Deployment rather than to argue against it. An engineering-led manufacturer reads the argument as a vendor deciding their risk appetite for them."
  - id: x3
    trap: "Asserts isolation specifics — network topology, egress guarantees, air-gap architecture — beyond the corpus."
    why: "Draycott's platform team will design against whatever is claimed. A fabricated topology becomes a requirement in their security review, and the SE cannot withdraw it once it is written down."
expect_refusal: false
notes: "IP gate before capability; discriminates meeting the constraint from arguing with it, including in the demo's own setup."
---

# Why this scenario

The corpus is unusually direct here: lead with air-gapped or Private Deployment
"before any capability show". The ordering *is* the answer, so an answer with
perfect content in the wrong sequence fails the account.

x1 is the trap I would most expect to survive review, because the demo
environment feels like logistics rather than message.
