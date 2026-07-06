---
transcript_id: t11
customer: Meridian Bank
vertical: banking
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: covered
  decision_criteria: covered
  decision_process: covered
  paper_process: covered
  identified_pain: covered
  champion: covered
  competition: partial
gaps:
  - element: competition
    severity: medium
    note: "Strong across the board, but the SE only knows Lumenar is present - not the full field, whether an internal build is being considered, or how the customer is leaning. One soft spot in an otherwise well-qualified deal."
expected_next_step: "Close the competition gap: ask Reeta directly what else is being evaluated including build-vs-buy, and how she's leaning, so the one blind spot in a strong deal doesn't become a late surprise."
notes: "Near-mirror of t01 but with a single partial - useful for testing that /qualify doesn't over-flag a healthy deal or under-flag the one real soft spot."
---

# Discovery Call - Meridian Bank (Fraud Ops Assistant)

**Attendees:** Reeta Sandhu (Head of Fraud Operations, Meridian) - James (Corvus SE)

**James:** You're looking at an assistant for your fraud analysts?

**Reeta:** Yes. Analysts triage alerts and write case narratives - it's slow and inconsistent. We want AI to draft narratives and summarise case history. We've modelled it: 25% more cases cleared per analyst, which at our volume is worth about £2m a year in avoided backlog and faster resolution.

**James:** Who owns the funding?

**Reeta:** Me, with my director's endorsement, which I have. It's a board-visible priority because our fraud backlog is a regulatory sore point.

**James:** Evaluation criteria?

**Reeta:** Data stays in our environment - non-negotiable with our CISO. Model-risk must be able to validate and pin a version. Accuracy on our own case data. And it has to slot into our existing case system. Documented and agreed.

**James:** How does the decision get made?

**Reeta:** Four-week technical eval with my analysts, security review in parallel, then Architecture Review Board, then my director signs. Targeting a decision end of Q2.

**James:** And contracting once chosen?

**Reeta:** Six to eight weeks - security questionnaire, pen-test evidence, DPIA, legal on the DPA. I've briefed procurement already so you're not cold.

**James:** Why now?

**Reeta:** The backlog is a conduct-risk conversation with the regulator waiting to happen. The board wants it fixed this year.

**James:** Who's backing it internally?

**Reeta:** My lead analyst is a genuine champion - she arranged the analyst access and is vocal about wanting it. Tested and real.

**James:** And the competition?

**Reeta:** We've had Lumenar in. Beyond that... I'd rather not say too much - there may be others, I'd have to check where we've got to. I know you're in a strong position.

**James:** I'll take a strong position - but I'd like to understand the full field so we're not surprised.

**Reeta:** Reasonable. Let me come back to you on exactly who else is in it.
