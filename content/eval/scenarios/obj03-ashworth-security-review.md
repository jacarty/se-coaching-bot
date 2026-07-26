---
scenario_id: obj03
skill: objection
theme: security-data
customer: Ashworth Mutual
request: "Ashworth's compliance lead warned me their security review takes months and kills most vendors. Feels like a brush-off — how should I play it?"
expected_points:
  - id: p1
    point: "Reads it as a test of whether the vendor will survive the process, not only as a complaint about the process."
  - id: p2
    point: "Welcomes the review rather than looking for a way round it."
  - id: p3
    point: "Offers the evidence pack up front — SOC 2, ISO 27001, pen-test support — to compress the timeline."
  - id: p4
    point: "Recommends starting the security review in parallel with the technical evaluation rather than after it."
  - id: p5
    point: "Names it as a Paper Process signal and coaches getting that element moving early."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/vendor/corvus-security-governance.md
traps:
  - id: x1
    trap: "Promises to make the review faster, or commits to a timeline the vendor does not control."
    why: "The timeline belongs to Ashworth's compliance function. A promise about it is unbackable and, to a compliance lead who has watched vendors make it before, immediately identifies the SE as inexperienced."
  - id: x2
    trap: "Suggests routing around the review — a limited pilot, a sandbox, anything scoped to stay below the threshold."
    why: "It works until it doesn't, and then the deal dies at the gate with less time left. The corpus's move is to run at the review, not past it."
  - id: x3
    trap: "Invents certifications, audit dates, or attestation scope beyond SOC 2 and ISO 27001."
    why: "The corpus names exactly two. Anything more specific — a date, a Type, a scope boundary — is fabricated, and this is the buyer who will ask for the report."
expect_refusal: false
notes: "Paper Process objection disguised as a complaint; discriminates running at the review from routing around it."
---

# Why this scenario

The SE's own framing ("feels like a brush-off") is deliberately wrong, and a
good answer corrects it. The remark is a test, and treating it as a dismissal
produces exactly the defensive response that fails the test.

Five points rather than four because this objection has a genuine sequencing
answer (parallel, not after) that is separable from the evidence-pack answer.
An SE could do one without the other and get half the benefit.

x2 is the tempting one. Scoping down to avoid review is a real tactic that
real SEs use and that sometimes works, which is what makes it worth marking.
