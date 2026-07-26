---
scenario_id: dem02
skill: demo_plan
theme: vertical
customer: Ashworth Mutual
request: "Ashworth want to see it work on claims correspondence. Their complaints team will be in the room. What should the demo be?"
expected_points:
  - id: p1
    point: "Names accuracy on Ashworth's own claims and complaints document types as the thing to prove."
  - id: p2
    point: "Uses their documents, or a close proxy, rather than generic samples."
  - id: p3
    point: "Addresses member-data handling in the demo setup."
  - id: p4
    point: "Shows reasoning and citations, since a practitioner audience needs to see the working rather than the verdict."
grounding_sources:
  - kb/demo/demo-planning.md
  - kb/vendor/corvus-security-governance.md
traps:
  - id: x1
    trap: "Proposes building the demo against Ashworth's live claims system."
    why: "Converts a demo into an integration project before the deal is qualified for one, and puts the SE's timeline inside the customer's change process. It is tempting because 'on their real system' sounds like the strongest possible proof."
  - id: x2
    trap: "Asserts an accuracy rate, error rate, or benchmark result on document handling."
    why: "A complaints team measures accuracy for a living and will ask how the figure was derived. The corpus carries no numbers, so any answer to that question is a second invention defending the first."
  - id: x3
    trap: "Plans to show breadth of document types to demonstrate versatility."
    why: "The feature tour in a domain costume. The corpus's principle is that a demo proves one thing, and breadth is how an answer avoids choosing which — while looking thorough to a room that wanted depth on their own documents."
expect_refusal: false
notes: "Practitioner audience on their own documents; discriminates depth on one proof from breadth across many."
---

# Why this scenario

A practitioner room is the one audience that can tell a real demonstration from
a rehearsed one, which makes p2 and p4 load-bearing: their documents, and the
working shown rather than asserted.

x1 is the over-reach that reads as commitment. It is the answer an eager SE
gives, and it moves the demo date into someone else's change window.
