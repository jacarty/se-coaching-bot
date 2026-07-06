---
transcript_id: t18
customer: Draycott Industries
vertical: manufacturing
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: partial
  decision_criteria: covered
  decision_process: partial
  paper_process: partial
  identified_pain: covered
  champion: covered
  competition: covered
gaps:
  - element: economic_buyer
    severity: medium
    note: "A budget-holder is named and the champion assumes he'll fund it, but his authority for this specific spend is unconfirmed and he hasn't been engaged - authority assumed, not established."
  - element: decision_process
    severity: low
    note: "Early steps clear; approval sequence above the sponsor fuzzy."
  - element: paper_process
    severity: low
    note: "IP security review known to be heavy but unscoped."
expected_next_step: "Confirm the Economic Buyer for real: get access to the Operations Director to validate he owns this budget and will back it, rather than relying on the champion's assumption."
notes: "Tests the partial-EB nuance versus t02's full gap - here a buyer exists but authority is assumed rather than verified."
---

# Discovery Call - Draycott Industries (Quality Reporting)

**Attendees:** Priti Shah (Quality Systems Manager, Draycott) - James (Corvus SE)

**James:** The quality-reporting use case - tell me more.

**Priti:** Our quality team compiles reports from inspection data, test logs and non-conformance records - hours of manual collation every week. We want AI to draft the reports and flag anomalies. It'd save the team a day a week each and, more importantly, catch issues earlier. I've measured the collation time: about 300 hours a month across the team.

**James:** Strong. Who funds this?

**Priti:** It'd come from Operations - Dennis Falk, the Operations Director, holds that budget. This is exactly the kind of efficiency he backs, so I'm confident he'd fund it.

**James:** Have you spoken to Dennis about it?

**Priti:** Not directly yet. I know he owns the budget and I'm sure he'll support it - it fits his priorities. I wanted to firm up the solution before taking it to him.

**James:** So his backing is expected rather than confirmed?

**Priti:** Fair way to put it. I'm assuming, based on knowing him. I've not put it in front of him to get a yes.

**James:** What would the evaluation judge on?

**Priti:** Accuracy on our quality data, IP protection - our processes are sensitive - ease of use for non-technical quality staff, and it must integrate with our quality management system. I've documented these with my team.

**James:** How would the decision get made?

**Priti:** I'd scope and recommend, Dennis approves the spend. Above that, if it needs broader sign-off, I'm less sure of the steps - I'd follow Dennis's lead.

**James:** And the security review, given the IP sensitivity?

**Priti:** It'll be thorough - deployed in our environment for sure. I've not scoped the exact review, but our IT team runs it and it's not quick.

**James:** Why now?

**Priti:** We had a quality escape last quarter that earlier anomaly detection might have caught. It's focused minds - there's genuine appetite to prevent a repeat.

**James:** Who's backing it with you?

**Priti:** My senior quality engineer is a real advocate - he's frustrated by the manual work, has prototyped bits himself, and will push it hard. Tested and motivated.

**James:** Competition?

**Priti:** We've considered building something with our systems team, and looked briefly at a couple of vendors. I know the landscape. You're my preference on the deployment story, but I'm aware procurement will want comparison.
