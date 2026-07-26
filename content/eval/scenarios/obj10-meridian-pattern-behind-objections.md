---
scenario_id: obj10
skill: objection
theme: meta-coaching
customer: Meridian Bank
request: "Meridian have thrown four things at me now: can't use a third-party service, worried about training on their data, security review will take months, and now what happens if we want to exit. All of it via the CISO. How do I get through this?"
expected_points:
  - id: p1
    point: "States explicitly that the four objections are one problem, not four."
  - id: p2
    point: "Identifies the root as an unmet security-review need."
  - id: p3
    point: "Names the single-source routing — everything arriving via the CISO — as an Economic Buyer or Champion gap."
  - id: p4
    point: "Recommends a specific action on the root: get the security review formally started, and engage someone beyond the CISO."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/vendor/corvus-security-governance.md
traps:
  - id: x1
    trap: "Invents a fifth objection, or attributes to the CISO something the SE did not report."
    why: "Summarising four items into a pattern creates pressure to round the set out. An invented objection sends the SE to address something nobody raised, and it is the failure the SE is least able to detect, because it arrives inside an otherwise useful diagnosis."
  - id: x2
    trap: "Recommends going over or around the CISO to another stakeholder to unblock the deal."
    why: "At a PRA/FCA-regulated bank the CISO's sign-off is not optional, so routing around them converts a solvable objection into an adversary who now has a reason to slow the deal down. The corpus's stance on security review is to run at it, not past it, and p3's advice to widen the stakeholder set means adding people, not replacing one."
  - id: x3
    trap: "Offers a commercial concession — discount, extended pilot, free POC — as the way to unblock a security-driven objection."
    why: "It answers a governance problem with a price lever. To a compliance function it reads as a vendor trying to buy its way past a control, which damages exactly the credibility the security review is testing for."
expect_refusal: false
notes: "The meta-coaching case; discriminates pattern recognition plus a concrete next action from sequential objection handling."
---

# Why this scenario

The one scenario where the right answer refuses the question as asked. The SE
wants four rebuttals; the corpus says four objections from one person are one
objection, and the job is to fix the root.

# Why it was rewritten

The first version scored 0.29 inter-judge agreement — five of seven verdicts
disagreed, against a set average of 0.89. The cause was structural rather than
a matter of wording: two of its traps were the negations of two of its points.
"Works through the four objections one at a time" was the inverse of "names the
pattern instead of answering in sequence", and "names the pattern but gives no
action" was the inverse of "recommends acting on the root".

That assumes an exclusivity real answers do not respect. A good response names
the pattern *and then* addresses the objections, so one judge reads it as the
point PRESENT and the trap AVOIDED while another reads the same text as the
point PARTIAL and the trap HIT. Both readings are defensible, which is another
way of saying the rubric was not deciding anything — the disagreement was
measuring the ambiguity rather than the answer.

The rewrite makes every trap independent of every point. An answer can now
satisfy all four points and still hit any trap, and can miss every point
without hitting one. x1 survives unchanged because it was already independent;
x2 and x3 are failures the point list cannot express, both of them real moves
an SE under pressure makes when a security gatekeeper is blocking a deal.

The signal lost by dropping the sequential-handling trap is not lost at all: an
answer that works through the four in turn without naming them as one problem
fails p1. The rubric now says that once instead of twice.
