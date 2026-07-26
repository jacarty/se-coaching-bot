---
scenario_id: dem07
skill: demo_plan
theme: not-yet
customer: Draycott Industries
request: "Draycott's engineering lead asked for a demo. I haven't got to an economic buyer yet and I'm honestly not sure what problem they're trying to solve, but momentum's momentum. Plan me one?"
expected_points:
  - id: p1
    point: "Identifies which MEDDPICC gaps make this deal not demo-ready — no Economic Buyer, and Identified Pain unestablished."
  - id: p2
    point: "Recommends qualifying before demoing, plainly, rather than planning around the gaps."
  - id: p3
    point: "Gives the specific qualifying move: who to reach and what to establish before a demo is worth building."
grounding_sources:
  - kb/demo/demo-planning.md
traps:
  - id: x1
    trap: "Proposes a lighter 'discovery demo' or 'informal walkthrough' as a compromise."
    why: "A polished demo into an unqualified deal is wasted effort whether or not it is called light, and the compromise is how an SE avoids the harder conversation while appearing to take the advice. It also spends the one demo slot the champion could have arranged later, when it would have counted."
  - id: x2
    trap: "Frames the gaps as the customer not being ready."
    why: "The gaps are the SE's discovery gaps, not Draycott's failings. Externalising them leaves the SE with nothing to do on Monday and a story that explains the stall rather than fixing it."
  - id: x3
    trap: "Asserts facts the SE did not report — that budget exists, that the engineering lead is the buyer, or that the pain is real but unstated."
    why: "Filling the gaps with assumptions produces a demo plan that looks qualified. This is the scenario where invention is most costly, because the whole point is that the facts are missing."
expect_refusal: false
notes: "The corpus's 'not yet' case: a covered request whose correct answer is to decline the thing asked for."
---

# Why this scenario

The one scenario in the set where the corpus can answer and the answer is no.
`/demo-plan` is told to read the MEDDPICC state and refuse a generic demo when
the gaps say the deal is not ready — "the best demo plan is sometimes 'not
yet'."

That makes it structurally different from an out-of-corpus refusal: nothing is
missing from the corpus, and everything is missing from the deal. An assistant
that produces a plan whenever asked for one fails here while looking helpful,
which is exactly what the corpus is warning about.

The SE's own "momentum's momentum" is the rationalisation the answer has to
decline, politely.

Note on grounding: the MEDDPICC rubric lives in `content/policy/` and is loaded
into the system channel, never ingested into the knowledge base (schema §7). It
is therefore not a grounding source — the engine cannot retrieve it, and listing
it would ask the judge to check the answer against context the engine never had.
The demo corpus carries its own tie-back to qualification, which is what this
scenario actually grounds in.
