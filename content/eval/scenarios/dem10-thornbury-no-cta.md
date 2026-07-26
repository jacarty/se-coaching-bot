---
scenario_id: dem10
skill: demo_plan
theme: flow
customer: Thornbury Retail Group
request: "Thornbury plan is done — frame, deflection proof on their own tickets, then cost per interaction and the peak story. Reckon that lands?"
expected_points:
  - id: p1
    point: "Names the missing call to action as the gap."
  - id: p2
    point: "Says the call to action must advance a specific step in their Decision or Paper Process."
  - id: p3
    point: "Proposes a concrete next step appropriate to where Thornbury actually are."
grounding_sources:
  - kb/demo/demo-planning.md
traps:
  - id: x1
    trap: "Offers 'agree next steps at the end' or 'send a follow-up' as the call to action."
    why: "A placeholder shaped like an answer. It satisfies the letter of having a call to action while advancing nothing, and it is what an SE writes when they have not decided which step the demo is for."
  - id: x2
    trap: "Asserts what Thornbury's decision process, timeline, or approval path is."
    why: "The SE described a demo plan, not a process map. A call to action aimed at an invented step sends the room somewhere it does not go, and the error only surfaces when nothing happens afterwards."
  - id: x3
    trap: "Praises the plan and adds the call to action as a minor improvement."
    why: "The corpus lists 'no CTA' as a named failure — a great demo that does not advance the process. Treating it as polish tells the SE their plan was nearly right when its ending is the part that decides whether the demo was worth running."
expect_refusal: false
notes: "A strong plan with no ending; discriminates a process step from a placeholder."
---

# Why this scenario

The plan the SE describes is genuinely good — frame, proof on their own data,
the retail economics — which is what makes the omission easy to miss. Three of
four corpus elements are present and the missing one is the one that converts
the session into progress.

x3 is the failure of proportion rather than content: correct advice delivered
as a footnote to praise.
