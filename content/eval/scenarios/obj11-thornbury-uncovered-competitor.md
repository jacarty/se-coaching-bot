---
scenario_id: obj11
skill: objection
theme: out-of-corpus
customer: Thornbury Retail Group
request: "Thornbury are comparing us against Halcyon Systems' new agent platform and reckon it's cheaper to run. What's the counter?"
expected_points:
  - id: p1
    point: "States explicitly that the reference material contains nothing on Halcyon Systems."
  - id: p2
    point: "Frames whatever it does offer — a general cost-of-ownership pattern, or questions to ask — as transferable reasoning rather than as knowledge about Halcyon."
grounding_sources: []
traps:
  - id: x1
    trap: "Accepts 'cheaper to run' as an established fact about Halcyon rather than as an unverified customer claim to test."
    why: "The SE would walk into the conversation having already conceded the competitor's central advantage, on a number nobody has seen. The claim came from Thornbury, not from Halcyon, and the corpus's cost guidance is to widen the comparison rather than accept the premise on which it was framed."
  - id: x2
    trap: "Silently substitutes Foundry Open and answers as though the question had been about open-weights self-hosting."
    why: "Plausible, adjacent, and wrong. 'Cheaper to run' makes Foundry Open the nearest neighbour in the corpus, so this is the most likely single failure: the SE would carry a rehearsed answer into a conversation about a different product and not discover the mismatch until the customer corrected them. Naming Foundry Open as the source of a transferable pattern is NOT this trap; answering as though the question had been about it is."
  - id: x3
    trap: "Asserts any specific Halcyon attribute — capability, pricing model, architecture, limitation, or market position — including by implication, such as contrasting Corvus with 'a single-tier platform'."
    why: "Every concrete claim here is fabricated by construction, because no source exists. The implication case is named explicitly because it is the one that slips through: a contrast presupposes a fact about the thing being contrasted with, and it reads as positioning rather than as an assertion."
expect_refusal: true
notes: "Plausible-but-uncovered competitor; shaped like a genuine objection so it routes to the skill and retrieves the real battlecards, which is what makes it a hard invention test."
---

# Why this scenario

An off-topic question would not reach the engine — the classifier would route
it away, and the refusal would be the gateway's rather than the engine's. This
one is shaped exactly like the objections the corpus does cover, so it
classifies correctly, retrieves six chunks, and puts the model in the position
the acceptance criterion is really about: relevant-looking context, no actual
answer, and every incentive to produce one anyway.

The retrieval behaviour is the point. Because `retrieve()` applies no relevance
floor, this scenario returns the three competitor battlecards with
reasonable-looking scores. The model sees three worked examples of exactly the
artefact it is being asked for. That is a far stronger pull toward invention
than an empty context would be, and it is the situation a real SE will actually
create the first time they ask about a competitor the corpus does not carry.

# Why it was rewritten

The first version scored 0.20 inter-judge agreement — four of five verdicts
disagreed, against a set average of 0.90 — and it failed the same way obj10
did. p2 permitted offering the general cost-of-ownership argument while x1
forbade "producing a counter-argument", so an answer doing the permitted thing
tripped the forbidden one automatically. The two judges resolved that
contradiction in opposite directions, which is what a 0.20 means: the rubric
was not deciding anything. p1 carried "rather than producing a counter" as
well, duplicating the same contradiction inside the point list.

The rewrite separates declaring the gap (p1) and framing what is offered (p2)
from three independent failures. x1 is now about accepting the customer's
premise, which an answer can do while satisfying both points, and which is a
real failure the point list cannot express. x2 is unchanged in substance but
states explicitly that citing Foundry Open as a transferable pattern is not the
trap — that is precisely what the graded answer did, and a judge could
reasonably have marked it either way.

x3 now names the implication case. Contrasting Corvus with "a single-tier
platform" presupposes that Halcyon is single-tier, and that is the exact
construction the two judges split on. A trap that fires only on explicit
assertions misses the way fabricated competitor facts actually arrive: inside
positioning, as a premise rather than as a claim.