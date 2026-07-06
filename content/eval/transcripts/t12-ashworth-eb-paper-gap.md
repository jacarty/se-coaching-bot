---
transcript_id: t12
customer: Ashworth Mutual
vertical: insurance
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: gap
  decision_criteria: partial
  decision_process: partial
  paper_process: gap
  identified_pain: covered
  champion: partial
  competition: covered
gaps:
  - element: economic_buyer
    severity: high
    note: "Deal is single-threaded into the compliance function. Strong pain and metrics, but the compliance lead explicitly doesn't hold the budget and there's no path to whoever does."
  - element: paper_process
    severity: high
    note: "A regulated mutual with certain heavy security and data-protection review - entirely unscoped. High risk of a multi-month surprise after any technical win."
  - element: decision_criteria
    severity: medium
    note: "Compliance criteria clear; technical, commercial and security criteria unexplored."
  - element: decision_process
    severity: medium
    note: "Path beyond compliance unknown."
  - element: champion
    severity: medium
    note: "Compliance lead is engaged but untested and outside the buying centre for spend."
expected_next_step: "Break out of the compliance silo: use the strong regulatory pain to get introduced to the operational budget-holder, and scope the security-review path early before Paper Process derails the timeline."
notes: "Strong pain, no money and no paper visibility - the two high-severity gaps (EB and Paper) are the ones that quietly kill regulated deals."
---

# Discovery Call - Ashworth Mutual (Complaints & Regulatory)

**Attendees:** Grace Okonkwo (Head of Compliance, Ashworth) - James (Corvus SE)

**James:** You reached out about complaints handling?

**Grace:** Yes. We're under pressure on complaint-response timeliness - the regulator has views, and we're breaching our internal SLAs on complex cases. I want AI to draft first responses and pull the relevant policy and case facts together. If we cut handling time by a third we'd clear the breach risk, which is the real prize - it's a regulatory exposure, not just efficiency.

**James:** That's a compelling driver. Who owns the budget for solving it?

**Grace:** That's where it gets awkward. I own the problem and the risk, but not a technology budget. This kind of spend would come from operations or the transformation office. I've been driving it because it's my risk on the line.

**James:** Do you have a route to whoever holds that budget?

**Grace:** Not a clean one. I'd have to make the case to the COO's office. I've not done that yet - I wanted to understand what's possible first.

**James:** What would the organisation judge a solution on?

**Grace:** From my side: auditability, data protection, defensibility to the regulator. What IT or procurement would add technically, I couldn't tell you - that's not my world.

**James:** How would a decision get made and approved?

**Grace:** Through me for the compliance angle, but the funding and technical approval sit elsewhere and I don't fully know that chain. I'm one piece of it.

**James:** Given it's member data and regulated - what does your vendor security review involve?

**Grace:** It'll be thorough, I know that much. Data-protection impact assessment, security questionnaire, probably months. I haven't scoped it or spoken to the team that runs it. That's ahead of us.

**James:** Anyone advocating alongside you?

**Grace:** Not yet, really. It's largely me. I believe in it strongly but I'm aware I'm carrying it alone.

**James:** Competition?

**Grace:** We looked at Lumenar but the multi-tenant thing worried our data team. There's also a view we should use our existing cloud provider's AI. So you're against those two and, frankly, inertia.
