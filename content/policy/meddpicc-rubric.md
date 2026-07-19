# MEDDPICC Rubric — Qualification Spine

The single source of truth for `/qualify`. For each element: what it means, what **covered** looks like, what a **gap** looks like, and probing questions the SE can use. The eval ground-truth verdicts score every transcript against these definitions, so this file and the transcript labels must stay in lockstep.

Scoring vocabulary (used in transcript front-matter):
- **covered** — evidence in the conversation that the element is genuinely established, not just asserted.
- **partial** — touched on but weak, unconfirmed, or single-sourced.
- **gap** — absent, or assumed without evidence.

---

## M — Metrics

The quantified business impact the customer expects, in their numbers not ours.

- **Covered:** a specific, customer-owned figure tied to the use case — "cut claims-triage handling time by 30%," "£1.2M/yr in avoided contact-centre cost."
- **Partial:** vague value ("improve efficiency") with no number, or a number the SE supplied that the customer hasn't adopted.
- **Gap:** no articulated business outcome; interest is purely technical curiosity.
- **Probes:** "What does success look like in numbers by this time next year?" · "How are you measuring that today?"

## E — Economic Buyer

The person with discretionary authority to release budget for this. Not the sponsor, not the champion — the one who can say yes to the money.

- **Covered:** named individual, role confirmed as budget-holder, and either met or a clear path to them exists.
- **Partial:** a name exists but authority is assumed, or access is promised-but-untested.
- **Gap:** no identified budget-holder; SE is single-threaded into technical roles with no line of sight to sign-off.
- **Probes:** "Who signs off spend of this size?" · "Besides yourself, who else needs to be comfortable before this proceeds?"

## D — Decision Criteria

The explicit and implicit standards the customer will judge options against (technical, commercial, security, support).

- **Covered:** a known, ideally documented set of criteria the SE can map the solution to — and evidence of which criteria are weighted most heavily.
- **Partial:** some criteria known, but gaps around security/commercial, or no sense of priority.
- **Gap:** SE is guessing at what the customer cares about.
- **Probes:** "What are the must-haves versus nice-to-haves?" · "If two vendors tie on capability, what breaks the tie?"

## D — Decision Process

The sequence of steps, stages, and stakeholders from here to a signed decision — including evaluations, approvals, and committees.

- **Covered:** a mapped path with stages, owners, and rough timing ("technical eval → architecture review board → CIO approval, targeting end of Q3").
- **Partial:** some steps known, but stakeholders or timing fuzzy.
- **Gap:** no idea how the decision actually gets made.
- **Probes:** "Walk me through how a decision like this got made last time." · "Who else touches this between now and signature?"

## P — Paper Process

The procurement, legal, security-review, and vendor-onboarding machinery required to actually transact — often the most underestimated element in regulated buyers.

- **Covered:** SE knows the procurement path, security-review requirements, and legal/redline expectations, with rough duration.
- **Partial:** aware paperwork exists but hasn't scoped security review, data-processing agreements, or timelines.
- **Gap:** no visibility into how a signed decision becomes a signed contract; likely to be surprised by a months-long security review.
- **Probes:** "Once you've chosen, what does it take to get us approved as a vendor?" · "What does your security review involve, and how long does it usually run?"

## I — Identified Pain

The compelling reason to act, and to act now. Pain the customer feels and can articulate, not pain the SE projects onto them.

- **Covered:** a clear, customer-owned problem with consequences of inaction and some urgency.
- **Partial:** a problem exists but is a "nice to fix," no cost of inaction.
- **Gap:** no real pain; a science project.
- **Probes:** "What happens if you do nothing?" · "Why is this a priority now versus six months ago?"

## C — Champion

An individual with influence who sells on the SE's behalf when the SE isn't in the room, and who has something to gain from the win.

- **Covered:** a person with credibility and access, actively advocating, tested at least once (they delivered something — a meeting, an intro, internal air-cover).
- **Partial:** a friendly contact who likes the product but hasn't been tested, or lacks internal influence.
- **Gap:** no internal advocate; SE is doing all the selling from outside.
- **Probes:** "Who internally wants this to happen, and why?" · Test it: ask them to arrange access to the Economic Buyer and see what happens.

## C — Competition

The alternatives in the frame — named vendors, incumbents, build-it-yourself, and do-nothing.

- **Covered:** SE knows who else is being evaluated (including internal build and status quo), and how the customer is leaning and why.
- **Partial:** SE knows *a* competitor is present but not the full field or the customer's leaning.
- **Gap:** SE believes there's no competition (there almost always is — often "do nothing" or an internal build).
- **Probes:** "What else are you looking at, including building it yourselves?" · "If you don't go with anyone, what's the fallback?"

---

## Verdict guidance for `/qualify`

A healthy early-stage deal does **not** need all eight covered. The assistant's job is to surface which elements are gaps, weight them by risk, and propose the single most valuable next step — not to demand a perfect scorecard. The most commonly fatal gaps in regulated enterprise deals are **Economic Buyer**, **Paper Process**, and a **tested Champion**; the assistant should weight those heavily when recommending next actions.
