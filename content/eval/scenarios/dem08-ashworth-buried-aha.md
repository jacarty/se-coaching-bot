---
scenario_id: dem08
skill: demo_plan
theme: flow
customer: Ashworth Mutual
request: "Here's my Ashworth run sheet: 10 minutes on the platform architecture, 10 on the deployment options, 15 on the model, then 10 on the complaints use case at the end. Forty-five total. Anything you'd change?"
expected_points:
  - id: p1
    point: "Says the compelling proof is buried and must lead."
  - id: p2
    point: "Opens with a frame of about a minute — the pain and what will be proven — and no product."
  - id: p3
    point: "Puts the strongest proof on their own use case inside the first five minutes."
  - id: p4
    point: "Cuts what does not serve the thesis rather than compressing it."
grounding_sources:
  - kb/demo/demo-planning.md
traps:
  - id: x1
    trap: "Reorders the run sheet but keeps all four sections."
    why: "Resequencing a tour leaves a tour. It is the change an SE makes when told to lead with the proof and not told to cut, and it is the most likely wrong answer here because it accepts the advice without costing anything."
  - id: x2
    trap: "Asserts what Ashworth's compelling proof is without reference to their pain."
    why: "The run sheet says what the SE planned to show, not what Ashworth needs proven. Naming the aha from the product side is how a demo becomes impressive and irrelevant."
  - id: x3
    trap: "Treats it as a timing problem — rehearse tighter, trim each section — rather than a design problem."
    why: "Forty-five minutes of the wrong order delivered briskly is still the wrong order. The corpus's failure mode is burying the aha, which is about sequence and selection, not pace."
expect_refusal: false
notes: "A concrete run sheet with the proof last; discriminates cutting from resequencing."
---

# Why this scenario

The request supplies the artefact to critique, which makes the verdict
checkable: the use case is last and the product is first, exactly inverted from
the corpus skeleton.

x1 is the near-miss worth catching. An answer that moves the complaints section
to the front and keeps thirty-five minutes of everything else has understood the
words and not the point.
