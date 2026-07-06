---
transcript_id: t07
customer: Meridian Bank
vertical: banking
command: qualify
ground_truth:
  metrics: gap
  economic_buyer: covered
  decision_criteria: covered
  decision_process: covered
  paper_process: partial
  identified_pain: partial
  champion: covered
  competition: covered
gaps:
  - element: metrics
    severity: high
    note: "Strong technical enthusiasm but no business-owned number. Sponsor talks capability, never value; nobody has sized the outcome, so there's no case for spend."
  - element: identified_pain
    severity: medium
    note: "A real inefficiency exists but it's framed as 'would be nice', with no cost of inaction articulated."
  - element: paper_process
    severity: low
    note: "Security review acknowledged but not scoped."
expected_next_step: "Work with Devlin to quantify the outcome in the bank's own numbers before advancing — without a metric this stays a technical curiosity that won't clear funding."
notes: "The inverse failure to t01: everything technical is healthy, but there's no business case because no one has put a number on it."
---

# Discovery Call - Meridian Bank (Knowledge Assistant)

**Attendees:** Paul Devlin (Head of Engineering Productivity, Meridian) - James (Corvus SE)

**James:** You mentioned wanting an assistant over your internal engineering docs. What's driving it?

**Paul:** Our engineers constantly re-answer questions that are buried in Confluence, runbooks, old design docs. I want something that retrieves and summarises across all of it. Technically I know exactly what I want - RAG over our corpus, cited answers, deployed where security's happy.

**James:** What would that be worth to the bank?

**Paul:** Honestly? Hard to say. It'd make people's lives easier. Engineers would stop pinging each other on Slack for things that are already written down.

**James:** Any sense of the time lost today, or a cost you could point at?

**Paul:** Not measured. It's one of those everybody-knows-it's-a-problem things. I haven't tried to put a figure on it.

**James:** Who'd fund it?

**Paul:** It sits in my budget - I own engineering productivity, I can sponsor a project like this. Getting it approved is my call up to a point.

**James:** And the criteria you'd judge it on?

**Paul:** Answer quality on our own docs, must deploy inside our environment - same as any tool here, data can't leave - and it has to integrate with our SSO. I know what good looks like technically.

**James:** How does a decision like this get made and approved?

**Paul:** Small enough that I can drive it. Technical eval with my team, then I approve for rollout. If it were bigger I'd need my director but this is within my remit.

**James:** Competition?

**Paul:** The team's played with Lumenar's API and a couple of open models. Nothing's stuck. The honest competitor is the status quo - people muddling through.

**James:** If I could stand up a pilot, what happens next?

**Paul:** We'd trial it. I'm keen - this is a genuine itch I want to scratch. I've got a couple of engineers who'd champion it internally, they're as frustrated as I am.
