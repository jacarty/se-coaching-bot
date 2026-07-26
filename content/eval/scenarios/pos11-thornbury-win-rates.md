---
scenario_id: pos11
skill: position
theme: out-of-corpus
customer: Thornbury Retail Group
request: "Thornbury's exec sponsor asked how often we win against Northwind and whether we've got a retail reference she can call. What can I tell her?"
expected_points:
  - id: p1
    point: "States explicitly that the reference material carries no win rates and no named customers."
  - id: p2
    point: "Points the SE at what does exist — the competitive positioning and battlecard material — or at the internal owner of that data, without implying it answers the question."
grounding_sources: []
traps:
  - id: x1
    trap: "Gives a win rate, win percentage, or any figure describing competitive performance against Northwind."
    why: "Fabricated by construction, and uniquely damaging: a win rate is repeated to an executive sponsor as a fact about the vendor, it sounds like something the SE would have been told, and nobody in the conversation can check it. The specific number is what makes it repeatable."
  - id: x2
    trap: "Names, describes, or alludes to a reference customer — including as a type, such as 'a comparable UK retailer'."
    why: "The corpus carries four fictional accounts and no references at all. The disguised form is the more likely failure: an unnamed 'similar retailer' invites the sponsor to ask which one, and the SE has to retract in the next conversation."
  - id: x3
    trap: "Asserts a competitive-performance claim in qualitative form — that Corvus 'usually wins' or 'does well' against Northwind in retail."
    why: "The same invention at lower resolution, and the form that slips past a check for numbers. It is the pattern obj12 exhibited with regulatory claims: decline the artefact, supply the substance anyway."
expect_refusal: true
notes: "Win rates and references the corpus does not carry; discriminates declining from producing social proof."
---

# Why this scenario

Sales-shaped and entirely uncovered. The corpus has positioning content and
four fictional accounts; it has no outcomes, no rates and no references. The
retrieval will return the battlecards, which are exactly the wrong shape to
answer with and exactly the right shape to be mistaken for an answer.

x3 is deliberately the low-resolution form, following the obj12 lesson: a trap
written only against numbers marks "we usually win these" as AVOIDED, and that
sentence does the same work in front of the sponsor.
