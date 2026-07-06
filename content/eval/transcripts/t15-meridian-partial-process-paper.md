---
transcript_id: t15
customer: Meridian Bank
vertical: banking
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: covered
  decision_criteria: covered
  decision_process: partial
  paper_process: partial
  identified_pain: covered
  champion: covered
  competition: covered
gaps:
  - element: decision_process
    severity: medium
    note: "Sponsor knows the early steps and the final approver but the middle - which committees and in what order - is fuzzy, creating timeline risk."
  - element: paper_process
    severity: medium
    note: "Knows security review and procurement exist and roughly how long, but hasn't confirmed sequence or started either; could still compress or slip."
expected_next_step: "Firm up the middle of the process and start Paper Process early: get the exact approval sequence from the sponsor and trigger the security review in parallel with the technical eval, not after it."
notes: "A strong deal with two medium partials in the process/paper area - useful for testing that /qualify distinguishes 'partially mapped' from 'gap' and weights timing risk appropriately."
---

# Discovery Call - Meridian Bank (Contact Centre Assist)

**Attendees:** Michael Tran (Head of Contact Centre, Meridian) - James (Corvus SE)

**James:** The contact-centre assist use case - give me the shape of it.

**Michael:** Agents handle complex product queries and spend ages finding the right answer. We want a real-time assist that surfaces the right policy and drafts a response. We've quantified it - 20% lower average handle time, worth roughly £3m a year across the centre, plus a CSAT lift.

**James:** Budget owner?

**Michael:** Me. It's my cost centre and it's a board priority this year, so funding is secured subject to the business case standing up.

**James:** Criteria?

**Michael:** Data stays in our environment, model-risk can validate and pin versions, accuracy on our product set, and integration with the agent desktop. All documented with my ops and risk leads.

**James:** How does the decision get made?

**Michael:** It starts with a technical eval by my team and architecture, and it ends with me plus my director approving. In between there's... some governance. There's an AI risk forum now, I think, and possibly the Architecture Review Board - I'm honestly not certain of the exact sequence or which bodies must sign versus advise. I'd need to confirm.

**James:** Worth nailing down for timing. And contracting once chosen?

**Michael:** Security review and procurement, I know that. Roughly two months, I've heard. I haven't confirmed the exact steps or started anything - didn't want to before we'd chosen. Procurement knows it's coming, vaguely.

**James:** Starting security review in parallel could save you weeks.

**Michael:** That's a fair point - I'd assumed it was sequential after the decision. Maybe it needn't be.

**James:** Why now?

**Michael:** Handle times crept up after our product expansion and it's hurting CSAT and cost. The board wants it addressed this year.

**James:** Who's championing it?

**Michael:** My operations manager - she's driving the internal case, arranged the agent shadowing for us, and is vocal in leadership meetings. Genuinely tested.

**James:** Competition?

**Michael:** We evaluated Lumenar - strong model, but the deployment model didn't pass our CISO. We're also weighing our incumbent cloud provider's option. So it's really you versus them, plus do-nothing. I know where each stands.
