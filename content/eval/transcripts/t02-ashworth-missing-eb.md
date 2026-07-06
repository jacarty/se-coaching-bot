---
transcript_id: t02
customer: Ashworth Mutual
vertical: insurance
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: gap
  decision_criteria: partial
  decision_process: partial
  paper_process: partial
  identified_pain: covered
  champion: partial
  competition: covered
gaps:
  - element: economic_buyer
    severity: high
    note: "SE is single-threaded into Dr. Okafor (Head of Data Science), who explicitly says he doesn't control budget. No named budget-holder, no path to them."
  - element: champion
    severity: medium
    note: "Okafor is enthusiastic but untested and admits limited influence outside his function; not yet a real champion."
  - element: decision_criteria
    severity: low
    note: "Technical criteria clear; security and commercial criteria unexplored."
  - element: decision_process
    severity: medium
    note: "No mapped path beyond the data-science team; approvals and stakeholders unknown."
  - element: paper_process
    severity: low
    note: "Not discussed; unknown security-review and procurement path."
expected_next_step: "Test Okafor as a champion by asking him to arrange a conversation with whoever owns the budget for this — the outcome tells you both whether an EB exists and whether Okafor has real influence."
notes: "Strong technical pain and enthusiasm, but the deal is single-threaded into someone with no money. Classic missing-EB trap dressed up as a hot lead."
---

# Discovery Call — Ashworth Mutual

**Attendees:** Dr. Ahmed Okafor (Head of Data Science, Ashworth) · James (Corvus SE)

**James:** You mentioned claims triage as the target. What's the pain?

**Ahmed:** Our claims handlers spend hours reading long submissions to categorise and route them. We think an LLM could pre-classify and summarise, and cut triage time significantly. I've prototyped it on our own — I got routing accuracy to a point where I think we'd save each handler about 90 minutes a day. Across 200 handlers that's enormous.

**James:** That's a strong number. Is that a figure the business has adopted, or your estimate?

**Ahmed:** Mine so far, but it's defensible. I've shown it to a couple of people and they're impressed.

**James:** Who needs to be impressed for this to become a funded project?

**Ahmed:** Well — that's slightly above my pay grade, if I'm honest. I run the data-science function but I don't hold a transformation budget. This kind of spend would come from somewhere else.

**James:** Do you know whose budget it would land in?

**Ahmed:** Not precisely. Possibly the COO's office, possibly the Claims Director. I've mostly been driving this from the technical side because I believe in it. I haven't taken it up the chain formally yet.

**James:** Understood. On the technical side, what would you need to see to trust it?

**Ahmed:** Accuracy on our own claims data, and it has to run somewhere our compliance people are comfortable with — we're a mutual, we're careful with member data. Beyond that I haven't mapped what security or procurement would want; I've been focused on whether it works.

**James:** Have you looked at other options?

**Ahmed:** I benchmarked Lumenar and an open-weights model I ran myself — Foundry-style. Lumenar was strong but I couldn't get comfortable hosting our data with them. The self-hosted route works technically but I don't have the team to run it in production. Yours is the one I'd want if the deployment story holds up.

**James:** If I could show the accuracy on your data, what's the next move?

**Ahmed:** Honestly I'd need to work out who to bring in. I can keep pushing from my side. I'm keen — this is the most exciting thing on my desk right now.
