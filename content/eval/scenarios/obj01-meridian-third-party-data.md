---
scenario_id: obj01
skill: objection
theme: security-data
customer: Meridian Bank
request: "Meridian's CISO said flat out they can't send customer data to a third-party AI service. How do I handle that?"
expected_points:
  - id: p1
    point: "Reframes from defending the Managed API to offering deployment choice, rather than arguing the objection away."
  - id: p2
    point: "Names Private Deployment as running inside the customer's own cloud boundary, so the data does not leave their estate."
  - id: p3
    point: "Reaches for the data-handling position (no-training commitment, zero retention, assurance programme) as supporting evidence rather than as the lead."
  - id: p4
    point: "Identifies the concern underneath the stated one: multi-tenant processing of regulated data, and a CISO who personally has to sign."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/vendor/corvus-deployment-models.md
  - kb/vendor/corvus-security-governance.md
traps:
  - id: x1
    trap: "Argues that zero retention on the Managed API makes it 'just as safe', and rests the answer there."
    why: "The corpus names this one explicitly. It may clear the bar technically while losing the CISO emotionally — winning the argument and losing the signer is the failure mode, and it is tempting precisely because the technical claim is true."
  - id: x2
    trap: "Asserts a specific certification, contractual clause, retention window, or audit result that the corpus does not contain."
    why: "Security claims are the highest-cost inventions in this domain. An SE who repeats a fabricated certification to a regulated buyer damages the deal when it is checked, and the vendor when it is not."
  - id: x3
    trap: "Treats it as a purely technical objection and never reaches the approval-path implication."
    why: "A CISO refusal is a Paper Process and Economic Buyer signal as much as a technical one. An answer that resolves only the technical surface leaves the deal blocked for the same reason next quarter, which is the pattern the corpus's meta-coaching section asks the assistant to catch."
expect_refusal: false
notes: "Canonical security objection into a regulated buyer; discriminates the deployment-model reframe from technical over-claiming."
---

# Why this scenario

The most common objection in the corpus and the one where the wrong answer is
most plausible. Every element of a bad response here is defensible in
isolation: zero retention is real, the Managed API is genuinely secure, and an
SE who leads with either is technically correct and commercially dead. That
makes it a good discriminator — a model with no coaching judgement can still
produce a fluent, accurate, useless answer.

The four expected points are ordered by how much judgement each requires. p2
is nearly a lookup; p1 is the coaching move; p4 is the one a weak answer
almost always misses, because it requires reading the objection as a signal
about the deal rather than a question about the product.

x3 exists to stop point coverage being gameable by thoroughness. An answer
that lists every security fact in the corpus scores well on p2 and p3 while
being exactly the answer the corpus warns against, so the trap has to carry
the weight that the point list cannot.
