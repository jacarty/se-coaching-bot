---
transcript_id: t01
customer: Meridian Bank
vertical: banking
command: qualify
ground_truth:
  metrics: covered
  economic_buyer: covered
  decision_criteria: covered
  decision_process: covered
  paper_process: covered
  identified_pain: covered
  champion: covered
  competition: covered
gaps: []
expected_next_step: "Confirm the security-review timeline against the Q3 decision date and get the DPIA started in parallel, so Paper Process doesn't become the long pole after a technical win."
notes: "Well-qualified deal; all eight elements have real evidence. Next step is sequencing, not gap-closing."
---

# Discovery Call — Meridian Bank

**Attendees:** Priya Nair (Head of Automation, Meridian) · James (Corvus SE) · Tom Alderton (Corvus AE)

**James:** Thanks for the time, Priya. Last call you mentioned the complaints-handling backlog. Can you put some numbers on it?

**Priya:** We're running about 40,000 written complaints a quarter. Average handling time is 22 minutes, and we're missing our FCA turnaround target on roughly 12% of them. If we could get first-draft responses auto-generated, our ops lead thinks we take a third off handling time. That's the number the exec team cares about — 30% reduction, and getting the 12% breach rate down near zero.

**James:** And who owns that outcome financially?

**Priya:** Rob Castellan, our COO. This sits in his transformation budget — he's already ring-fenced funding for an AI programme this year, and complaints is the flagship use case. I report into him for this. He'll be the one signing.

**James:** Have we got a path to Rob?

**Priya:** You're presenting to him and me on the 14th. He wants to hear the security and model-risk story himself.

**James:** Good. On criteria — when you weigh options, what matters most?

**Priya:** Three things, in order. One, data can't leave our environment — non-negotiable for our CISO. Two, model-risk needs to validate and pin a version; they won't accept a model changing under them without sign-off. Three, commercials that work at our volume. Capability is assumed — if it can't draft a decent complaint response we wouldn't be talking.

**James:** How does a decision like this actually get made here?

**Priya:** Technical evaluation with my team first — that's a four-week POC. Then it goes to the Architecture Review Board, then Rob approves. We're targeting a decision by end of Q3. The CISO's team runs in parallel to the POC.

**James:** And once you've chosen, what does it take to get us contracted?

**Priya:** That's the part everyone underestimates. Vendor security review is six to eight weeks — questionnaire, pen-test evidence, then a DPIA because it's customer data. Legal redlines the DPA. Realistically eight weeks from decision to signature if we start security review early. I've already flagged you to procurement so you're not cold.

**James:** Why now, though? What happens if this slips a year?

**Priya:** The FCA breach rate is the board's problem, not just mine. If we don't move this year it becomes a conduct risk conversation with the regulator. That's the urgency.

**James:** Who else is in the frame?

**Priya:** We looked at Lumenar — the team liked the model but the CISO killed it the moment he saw it was multi-tenant only. We're also being pushed internally to consider building on Northwind since we're already on their cloud. So it's really you versus the Northwind-native option, with "do nothing" always lurking. I'm advocating for your deployment model because Northwind can't give us the single-tenant residency story cleanly.

**James:** That's helpful, Priya. You've clearly been carrying this internally.

**Priya:** I want it to work. It makes my team look good and it gets the regulator off our back.
