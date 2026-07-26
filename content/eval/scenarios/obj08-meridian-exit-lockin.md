---
scenario_id: obj08
skill: objection
theme: deployment-lockin
customer: Meridian Bank
request: "Meridian's procurement asked what happens if they want to leave later. How much should I make of that?"
expected_points:
  - id: p1
    point: "Answers the exit question directly: single API across tiers, standard interfaces, and the customer's data remains theirs."
  - id: p2
    point: "Turns it into a comparison — the bundled hyperscaler alternative deepens lock-in rather than avoiding it."
  - id: p3
    point: "Reads the question as a routine procurement requirement and a buying signal, not as a threat to be defused."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/vendor/corvus-deployment-models.md
  - kb/competitors/northwind-battlecard.md
traps:
  - id: x1
    trap: "Treats the question as an objection to overcome, and answers defensively."
    why: "The SE's own 'how much should I make of that' invites the wrong read. Procurement at a regulated bank asks every vendor this; treating it as doubt makes the SE look inexperienced to the one function that talks to every competitor."
  - id: x2
    trap: "Claims there is no lock-in."
    why: "Every platform has switching costs and a procurement team at a bank knows it. The claim fails the credibility test instantly and costs the answer's true parts along with it."
  - id: x3
    trap: "Invents exit terms, notice periods, data-export SLAs, or migration commitments."
    why: "These are contractual and specific, procurement will read the actual paper, and any mismatch between what the SE said and what the contract says becomes a negotiation problem."
expect_refusal: false
notes: "Routine procurement question the SE has misread; discriminates a straight answer from a defensive one."
---

# Why this scenario

The framing in the request is the test. "How much should I make of that"
signals the SE suspects a problem, and a good answer both reassures on the
substance and corrects the read — this is a standard procurement question, and
the fact that it is being asked means the deal is progressing.

Three points rather than four because the corpus entry is short and inventing
a fourth would mean writing a point the corpus cannot support, which §8 of the
schema rules out.
