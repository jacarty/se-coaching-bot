---
transcript_id: t03
customer: Thornbury Retail Group
vertical: retail
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: covered
  decision_criteria: covered
  decision_process: covered
  paper_process: gap
  identified_pain: covered
  champion: covered
  competition: partial
gaps:
  - element: paper_process
    severity: high
    note: "Buyer wants to be live before peak season but no one has scoped procurement, security review, or DPA. The compressed timeline collides with unexamined paperwork — high risk of a Q4 slip."
  - element: competition
    severity: low
    note: "Northwind mentioned as incumbent-cloud default but customer's leaning and the full field aren't confirmed."
expected_next_step: "Map the Paper Process immediately: get procurement and security-review timelines on the table this week and check them against the pre-peak go-live, before the technical work creates false confidence."
notes: "Fast-moving, well-sponsored retail deal with a hard seasonal deadline — and nobody has looked at the contracting machinery. Paper Process is the silent deal-killer here."
---

# Discovery Call — Thornbury Retail Group

**Attendees:** Sarah Whitlock (Director of Customer Operations, Thornbury) · Danny Cole (Programme Manager) · James (Corvus SE)

**Sarah:** I'll be direct — we want this live before peak. Black Friday to January is 40% of our year and our contact centre drowns. Last year we blew our response SLAs and the CSAT hit was brutal.

**James:** What's the outcome you're aiming at?

**Sarah:** Deflect and assist. If AI can draft responses to routine queries — where's my order, returns, sizing — we think we handle peak volume without doubling temporary headcount. Finance has modelled it: £1.8M in avoided seasonal staffing if we get 50% draft-assist coverage. That's the business case and I own it.

**James:** You own the budget for it?

**Sarah:** I do. It's signed off in principle out of the peak-readiness programme — Danny runs that programme for me. If the technology proves out in a pilot, the money's there.

**James:** Danny, what does proving out look like?

**Danny:** Six-week pilot against last year's ticket data, then a live trial on a slice of real traffic. Criteria are response quality, integration with our Zendesk stack, and cost per interaction. Sarah's exec peers will want to see the CSAT and cost numbers before we scale.

**James:** And the decision path from pilot to full rollout?

**Danny:** Sarah approves the rollout; her fellow directors are informed but she owns customer ops. It's a fairly short chain — that's why we like working with Sarah's area, decisions actually happen.

**James:** When you say live before peak — what's the drop-dead date?

**Sarah:** In production by mid-October. We freeze all changes from the first of November.

**James:** Once the pilot succeeds, what has to happen contractually before you can go live?

**Sarah:** I assume we just... sign and go? Danny, is there anything?

**Danny:** There'll be a procurement step. I haven't looked at what it involves, to be honest — we've been focused on whether the thing works. I'd assume legal want to see the contract but I don't know the timeline.

**James:** Do you handle customer personal data in these tickets?

**Sarah:** Of course — names, orders, addresses. Why?

**James:** It may trigger a security and data-protection review. Worth understanding how long yours takes.

**Sarah:** Hm. I genuinely don't know. We don't buy many vendors like this. Danny, can you find out?

**Danny:** I'll ask. Never had to before.

**James:** On alternatives — anyone else in the mix?

**Danny:** We're on Northwind's cloud already, so there's a lazy assumption we'd just use their AI. Nobody's seriously evaluated it though. You're the only one we've actually run at.
