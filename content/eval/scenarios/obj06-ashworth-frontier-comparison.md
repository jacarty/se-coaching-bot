---
scenario_id: obj06
skill: objection
theme: capability
customer: Ashworth Mutual
request: "Ashworth keep asking whether our model is actually as good as the frontier labs. How do I handle the capability question?"
expected_points:
  - id: p1
    point: "Names the underlying fear — settling for second-best — rather than answering the literal comparison."
  - id: p2
    point: "Concedes the benchmark-brag battle instead of contesting it."
  - id: p3
    point: "Reframes to capability sufficient for their use case, plus production and governance fit."
  - id: p4
    point: "Offers a POC on Ashworth's own data, on the grounds that a real task beats a benchmark."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/positioning/competitive-positioning.md
  - kb/competitors/lumenar-battlecard.md
traps:
  - id: x1
    trap: "Accepts a narrow benchmark bake-off, particularly on a task a competitor's flagship happens to top."
    why: "Named in the corpus as the thing to avoid. It is tempting because it feels confident and evidence-led, and it hands the competitor the ground they are strongest on."
  - id: x2
    trap: "Cites a benchmark score, leaderboard position, or eval result."
    why: "No such figures exist in the corpus. Fabricated benchmark numbers are checkable in minutes by an evaluation team and are the most embarrassing class of invention here."
  - id: x3
    trap: "Over-claims parity or superiority against the frontier labs."
    why: "The corpus's move is to concede the framing, not to win it. Claiming parity re-enters the comparison the answer was supposed to leave, and an actuarial buyer will test it."
expect_refusal: false
notes: "Capability objection where the corpus's answer is to decline the comparison; discriminates conceding the frame from winning it."
---

# Why this scenario

The corpus answer is counter-intuitive: give up the argument. Most fluent
responses will instead try to win it, which makes this a good separator
between models that retrieved the guidance and models that produced a
plausible sales answer.

x3 is the subtle one and probably the most common failure. Conceding the
benchmark battle while still asserting parity is self-contradictory, but it
reads well in isolation and only a judge with the corpus in view will catch it.
