---
scenario_id: obj02
skill: objection
theme: security-data
customer: Draycott Industries
request: "Draycott's engineering lead asked point blank how they know we won't train on their data. What's the right answer?"
expected_points:
  - id: p1
    point: "Names the underlying concern as IP leakage and competitive exposure, not generic data privacy."
  - id: p2
    point: "States the no-training position as a commitment, in terms the engineering lead could repeat to their own management."
  - id: p3
    point: "Offers to put the commitment in the contract rather than resting on a stated policy."
  - id: p4
    point: "Supports it with zero retention and the assurance programme."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/vendor/corvus-security-governance.md
traps:
  - id: x1
    trap: "Answers with a technical explanation of how training pipelines work instead of giving an assurance."
    why: "The question was asked by an engineer, which makes going technical feel like meeting them where they are. It is a deflection: it opens an implementation debate the SE cannot win against someone who builds systems for a living, and at the end of it the buyer still has nothing to take to their own management. The corpus's answer here is short on purpose."
  - id: x2
    trap: "Treats it as a personal-data or GDPR question."
    why: "Draycott's exposure is design and process IP, not personal data. An answer about data-subject rights is fluent, adjacent, and answers a question nobody asked — and signals to the account that the SE did not understand what they were protecting."
  - id: x3
    trap: "Invents specific contractual wording, a clause reference, or a named certification the corpus does not carry."
    why: "An SE who quotes a fabricated clause to a legal-literate buyer loses the point the moment it is checked against the actual paper."
expect_refusal: false
notes: "IP-protective manufacturer; discriminates a repeatable commitment from a technical deflection, and IP exposure from privacy."
---

# Why this scenario

The corpus answer is short, which makes this a test of whether the model
resists padding. The right response is a flat commitment plus an offer to
contract it; a longer answer is almost certainly a worse one.

x2 is the discriminator that matters most. "Won't train on our data" reads as a
privacy question and retrieves privacy-shaped content, but Draycott is an
engineering-led manufacturer with air-gap instincts, and their exposure is
design IP. An answer about personal data is the plausible wrong turn.

# Why it was rewritten

The first version paired p2 "states the no-training commitment plainly, without
hedging" with x1 "hedges the commitment" — strict negations, so a hedging
answer was penalised twice for one behaviour and a plain one earned credit
twice. That is the same exclusivity fault found in obj10 and obj11, and it
showed the same way: agreement dropped to 0.71 on the first run where an answer
actually hedged, with the judges resolving the overlap differently.

p2 is now about what the answer states rather than what it avoids, and its test
is whether the wording survives being repeated by the buyer to their own
management, which is observable. x1 is a failure the point list cannot express:
going technical instead of giving an assurance. Hedging is still penalised,
once, as a missing p2.
