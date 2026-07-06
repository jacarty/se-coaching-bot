---
transcript_id: t19
customer: Meridian Bank
vertical: banking
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: covered
  decision_criteria: partial
  decision_process: covered
  paper_process: covered
  identified_pain: covered
  champion: covered
  competition: gap
gaps:
  - element: competition
    severity: high
    note: "Sponsor is convinced it's a two-horse race she's winning, but is unaware her own cloud-platform team is actively piloting the incumbent provider's AI in parallel - a hidden internal competitor with executive air-cover."
  - element: decision_criteria
    severity: medium
    note: "Functional and security criteria clear, but the strategic 'consolidate on one platform' criterion the platform team is pushing is unacknowledged and could reframe the whole evaluation."
expected_next_step: "Surface the hidden competition: probe the cloud-platform team's parallel activity and the consolidation agenda directly, and get ahead of the strategic criterion before it's used to reframe the decision away from you."
notes: "Banking competition-gap variant of t05 - the danger is an internal platform-team pilot with a consolidation narrative, invisible to the project sponsor."
---

# Discovery Call - Meridian Bank (Wealth Advisory Assist)

**Attendees:** Sofia Reyes (Head of Wealth Operations, Meridian) - James (Corvus SE)

**James:** The advisory-assist use case - where are we?

**Sofia:** Our advisers need fast, accurate answers on products and suitability while with clients. We want an assistant grounded in our product and compliance content. We've quantified it - advisers handling 15% more client meetings and better suitability consistency, worth around £2.5m in adviser capacity and reduced remediation risk.

**James:** Budget?

**Sofia:** Mine, endorsed by my director. It's funded - wealth is a growth priority.

**James:** Criteria?

**Sofia:** Data in our environment, model-risk validation and version pinning, accuracy on our product set, integration with the adviser platform. Documented with my risk lead. Though I'll say the strategic angle - how it fits our wider tech estate - keeps coming up from others, and I've not fully factored that in.

**James:** How does the decision get made?

**Sofia:** Technical eval, AI risk forum, Architecture Review Board, then my director and I approve. End of Q3 target. Well-trodden path.

**James:** Contracting?

**Sofia:** Security review, DPIA, procurement - about two months, procurement pre-briefed. I know this well.

**James:** Why now?

**Sofia:** Adviser capacity is capping our growth and remediation costs from inconsistent advice are real. Board wants it solved this year.

**James:** Champion?

**Sofia:** My operations lead - built the case with me, ran adviser interviews, presents to the risk forum. Tested and committed.

**James:** And competition - who else is in the frame?

**Sofia:** Really just you. We looked at Lumenar early, deployment didn't pass the CISO, so they're out. It's you versus do-nothing, and I'm confident.

**James:** Is your cloud-platform team involved at all in AI decisions?

**Sofia:** Funny you ask - they've got their own AI initiative running, exploring our incumbent provider's models. But that's a separate infrastructure thing, not my project. Different world.

**James:** Do they have a view on how wealth should source this?

**Sofia:** Now you mention it, their lead did ask pointedly why we weren't just using the platform they're standardising on. I brushed it off as infrastructure politics. Perhaps I shouldn't have - there's a consolidation drive I've been treating as noise.

**James:** It might be more than noise. Worth understanding what they're piloting and who's backing it.

**Sofia:** Hmm. You may be right. I've been assuming this was mine to decide.
