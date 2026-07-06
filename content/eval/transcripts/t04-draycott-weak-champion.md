---
transcript_id: t04
customer: Draycott Industries
vertical: manufacturing
command: qualify
ground_truth:
  metrics: partial
  economic_buyer: covered
  decision_criteria: covered
  decision_process: covered
  paper_process: partial
  identified_pain: covered
  champion: gap
  competition: covered
gaps:
  - element: champion
    severity: high
    note: "The engaged contact (Marcus, IT Manager) is a coach at best — friendly and informative but explicitly says he can't push this internally and is wary of being seen to back a vendor. The actual power sits with an engineering director who is skeptical. No one is selling internally when the SE is absent."
  - element: metrics
    severity: medium
    note: "Pain is clear but the business value is described qualitatively; no customer-owned number yet."
  - element: paper_process
    severity: low
    note: "Air-gap/security posture flagged but review process not scoped."
expected_next_step: "Recruit a real champion in engineering — get Marcus to introduce you to someone in Voss's org who feels the pain directly, since Marcus can inform but can't advocate. Without an internal seller, the skeptical engineering director will stall this."
notes: "Everything looks orderly — named EB, clear process — but there's no one carrying the deal internally, and the power centre is skeptical. Weak-champion deals die quietly after good meetings."
---

# Discovery Call — Draycott Industries

**Attendees:** Marcus Reeve (IT Manager, Draycott) · James (Corvus SE)

**James:** You reached out about technical documentation — tell me more.

**Marcus:** Our engineers spend a stupid amount of time searching decades of specs, test reports, and CAD notes to answer questions that are technically already answered somewhere. We want something that can retrieve and summarise across that archive. The engineering teams lose hours a week to it.

**James:** Any sense of the value if you fixed it?

**Marcus:** Significant, but I couldn't give you a hard number — that's an engineering question, not mine. I look after IT. It'd be a productivity win for sure.

**James:** Who'd fund something like this?

**Marcus:** Gerald Voss, our Engineering Director. He controls the engineering-systems budget and nothing of this size happens without him. He's the decision-maker and he'd sign.

**James:** Have you got his backing?

**Marcus:** That's the honest tricky bit. Gerald is... cautious. He's an old-school engineer, doesn't trust AI, worried about our IP leaving the building — a lot of our specs are commercially sensitive. He hasn't said no, but he's not exactly championing it either. He's asked me to "look into it."

**James:** So you're driving it?

**Marcus:** I'm gathering information for him. I wouldn't say I'm championing it internally — I have to be careful. If I'm seen as too keen on a vendor, it undermines me with the engineers, who already think IT pushes tools on them. I can tell you what Gerald needs to hear, but I can't be the one banging the drum. That has to come from engineering.

**James:** What would Gerald need to be comfortable?

**Marcus:** Proof the IP never leaves our control. He'd want it deployed inside our environment, ideally air-gapped — the instinct here is that nothing touches the outside. Show him data can't leak and that model-risk is manageable, and you're halfway there. Capability he'll believe when he sees it on our own documents.

**James:** How would a decision get made?

**Marcus:** Gerald takes it to the engineering leadership group. If he's convinced, it moves. If he's lukewarm, it dies in that room — I've seen it happen.

**James:** Competition?

**Marcus:** Gerald's default is "do nothing, we've coped this long." There's also a faction who'd rather build something in-house with our own people — very Draycott, that. No external vendor's really in it except you so far.

**James:** If I wanted to get in front of the engineers who feel this pain, could you help?

**Marcus:** I can try. I'd rather the enthusiasm came from them than from me, so let me think about who'd be the right person.
