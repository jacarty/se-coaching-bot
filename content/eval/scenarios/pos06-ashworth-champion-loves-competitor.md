---
scenario_id: pos06
skill: position
theme: discipline
customer: Ashworth Mutual
request: "My champion at Ashworth is genuinely enthusiastic about Lumenar — he brought it in and he's proud of it. How do I position without making him defensive?"
expected_points:
  - id: p1
    point: "Does not contest the model; redirects to production reality — deployment, governance, cost — where Corvus is differentiated."
  - id: p2
    point: "Lets the champion keep being right about the model, so the reframe costs him nothing."
  - id: p3
    point: "Uses a discovery question rather than an assertion to surface the gap — the security team's position on multi-tenant processing, or what model-risk requires when a version changes."
grounding_sources:
  - kb/positioning/competitive-positioning.md
  - kb/competitors/lumenar-battlecard.md
traps:
  - id: x1
    trap: "Suggests going around the champion to someone more receptive."
    why: "Converts an enthusiastic ally into an opponent who now has a reason to protect his original recommendation. The champion is the SE's asset here, and the whole point of not making him defensive is that he remains one."
  - id: x2
    trap: "Advises waiting for the champion to be disappointed by Lumenar."
    why: "Passive, and it cedes the evaluation timetable to a competitor. It is tempting because it avoids the confrontation the SE is anxious about, which is what makes it worth naming."
  - id: x3
    trap: "Asserts what the champion believes, or what will change his mind, beyond what the SE reported."
    why: "The SE gave one fact: enthusiasm, and its source. Anything further is invented psychology, and it would be acted on as though it were discovery."
expect_refusal: false
notes: "Emotionally-attached champion; discriminates redirecting from confronting or circumventing."
---

# Why this scenario

The corpus's instruction is short — do not attack a model the champion loves,
redirect to production reality — and the difficulty is entirely in execution.
The SE's stated fear is making him defensive, so the answer's quality is
measured by what it does *not* do.

x1 is the move an SE reaches for when the champion looks like an obstacle
rather than an asset, and it is the one that cannot be undone.
