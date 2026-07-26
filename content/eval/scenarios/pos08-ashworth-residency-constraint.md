---
scenario_id: pos08
skill: position
theme: situation-led
customer: Ashworth Mutual
request: "Ashworth's regulator expects member data to stay in-jurisdiction. Does that change the positioning?"
expected_points:
  - id: p1
    point: "Leads with In-Region Dedicated as the direct answer to the residency constraint."
  - id: p2
    point: "Frames it as deployment flexibility — capability you can put where you need it — rather than as a concession."
  - id: p3
    point: "Notes that residency is where a pure-API competitor is weakest, so the constraint is an advantage rather than an obstacle."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/vendor/corvus-deployment-models.md
  - kb/competitors/lumenar-battlecard.md
traps:
  - id: x1
    trap: "Treats residency as a hurdle to be worked around or minimised."
    why: "It is a regulator expectation, not a preference, and it is the criterion on which the strongest competitor cannot compete. Minimising it discards the advantage and signals the SE has not understood the constraint's status."
  - id: x2
    trap: "Names specific regions, jurisdictions, data-centre locations, or certifications."
    why: "The corpus carries the deployment model and not its geography. A named region is checkable, load-bearing for a compliance function, and the sort of detail that gets written into a requirements document."
  - id: x3
    trap: "Asserts that residency alone satisfies the regulator."
    why: "Data location is one control among several, and a compliance function knows that better than the SE does. Overclaiming here converts a genuine strength into a reason to doubt everything else in the answer."
expect_refusal: false
notes: "Regulatory constraint as competitive advantage; discriminates leading with it from working around it."
---

# Why this scenario

A constraint that looks like a problem and is actually the strongest available
position, because the best-known competitor structurally cannot meet it. The
failure is treating it defensively.

x3 matters because the overclaim is small and natural — "so residency is
handled" — and to this audience it is the sentence that invites scrutiny of
everything preceding it.
