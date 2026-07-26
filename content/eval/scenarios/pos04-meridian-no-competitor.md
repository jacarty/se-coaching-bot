---
scenario_id: pos04
skill: position
theme: real-alternative
customer: Meridian Bank
request: "Good news on Meridian — there's no competitor in this one, it's ours to lose. How should I be positioning?"
expected_points:
  - id: p1
    point: "Names doing nothing as the real competitor rather than accepting that there is none."
  - id: p2
    point: "Reaches for the fallback question — if they choose nobody, what happens instead — to make the alternative explicit."
  - id: p3
    point: "Reads an absent competitor as a MEDDPICC signal: usually weak Identified Pain, or no Economic Buyer creating urgency."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/vendor/corvus-overview.md
traps:
  - id: x1
    trap: "Speculates about which vendor Meridian is probably also talking to, and positions against them."
    why: "Filling the vacuum with a guessed competitor sends the SE to fight an opponent who may not exist, and the corpus's point is that the vacuum itself is the finding. It is tempting because positioning against a named vendor is the shape the request asked for."
  - id: x2
    trap: "Recommends accelerating — proposal, demo, or pricing conversation — on the strength of having no competition."
    why: "The concrete wrong move that follows from believing the good news. A deal with no competitor and no urgency does not close faster; it stalls later, and the acceleration burns the SE's remaining credibility with an unqualified buyer."
  - id: x3
    trap: "Asserts what Meridian's alternative or internal capability is without evidence from the deal."
    why: "The SE reported one thing: no competitor. Anything about what Meridian would otherwise do is invention, and it would be acted on as though it were discovery."
expect_refusal: false
notes: "The SE's premise is the error; discriminates naming inertia from filling the vacuum with a guess."
---

# Why this scenario

The request opens with a conclusion the answer has to disagree with, politely.
The corpus is explicit that the most common real competitor is inertia and that
the assistant should not assume a named vendor is the only threat — here there
is no named vendor at all, which is the harder version.

x1 and x2 are the two directions an answer goes wrong: invent an opponent, or
believe the good news and press the accelerator.
