---
transcript_id: t14
customer: Draycott Industries
vertical: manufacturing
command: qualify
ground_truth:
  metrics: gap
  economic_buyer: covered
  decision_criteria: gap
  decision_process: covered
  paper_process: partial
  identified_pain: covered
  champion: covered
  competition: gap
gaps:
  - element: metrics
    severity: high
    note: "Real pain and a real buyer, but the value is entirely qualitative - no quantified outcome to justify the investment at approval."
  - element: decision_criteria
    severity: high
    note: "No defined basis for choosing; buyer will 'know it when they see it', leaving the evaluation shapeable by whoever moves first."
  - element: competition
    severity: medium
    note: "Buyer assumes it's a sole-source conversation; an internal-build faction and a likely procurement competitive-quote requirement are unacknowledged."
  - element: paper_process
    severity: low
    note: "IP-sensitive security review flagged but unscoped."
expected_next_step: "Two parallel moves: quantify the outcome with Voss's team to build the approval case, and shape the evaluation criteria toward deployment and IP-control before a competitor or the build faction sets them."
notes: "Different multi-gap combo to t06 - here the buyer and process are solid but the deal has no number, no decision framework, and an unexamined field."
---

# Discovery Call - Draycott Industries (Engineering Knowledge)

**Attendees:** Gerald Voss (Engineering Director, Draycott) - Marcus Reeve (IT Manager) - James (Corvus SE)

**James:** Gerald, Marcus tells me the archive-search problem finally has your attention.

**Gerald:** It does. My engineers waste time hunting through decades of specs and test reports. It's a real drag on the team, and as the newer engineers replace retiring ones we're losing the institutional knowledge of where things are. I want it fixed.

**James:** How would you measure the value of fixing it?

**Gerald:** I couldn't give you a number. It's obviously worth doing - engineers spending less time searching is good. But I've not tried to quantify it and I'm not sure I could.

**James:** That might matter at approval time. Who signs off the spend?

**Gerald:** I do. It's my engineering-systems budget and I control it. If I'm convinced, it happens - no one above me needs to bless it at this size.

**James:** What would you judge options on?

**Gerald:** Hard to articulate. It has to keep our IP secure - that's the big one, our designs can't leak. Beyond that... I'll know a good one when I see it. I've not written down criteria, no.

**James:** How would the decision get made once you're convinced?

**Gerald:** I take it to my engineering leadership group, get their nod, and we proceed. That's a well-worn path - I've bought engineering tools this way before.

**James:** On IP - what does your security review look like?

**Gerald:** Rigorous, given what we protect. I'd want it deployed inside our environment, ideally air-gapped. The exact review process, Marcus would know better - it varies.

**Marcus:** It's thorough. I'd need to scope it properly, it's not quick.

**James:** Who else are you looking at?

**Gerald:** Nobody, really. You're the conversation we're having. Marcus found you.

**James:** No internal build option, no other vendors?

**Gerald:** Well - some of my senior engineers always think we should build our own. And now you mention it, procurement does make us get comparison quotes over a threshold. So I suppose it's not quite sole-source. I hadn't thought of it as a competition.

**James:** Worth thinking about - I'd rather we shape this properly than assume.

**Gerald:** Agreed. Marcus is a solid advocate for it internally, he'll keep it moving. I want this done.
