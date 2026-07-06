# Battlecard — Northwind Cloud AI

**Archetype:** hyperscaler-native. Models bundled into a cloud platform the customer already runs. Convenient, sticky, commercially painless to adopt, rarely best-of-breed. Fictional; models the "just use our existing cloud provider's AI" competitive shape.

## How they show up

Usually not as an active sales motion — as an **assumption**. The customer already runs their estate on Northwind, their data already sits there, procurement is a formality, and there may be committed spend or credits to burn. The push often comes from a platform/cloud team wanting consolidation, or a board-level relationship ("why aren't we just using Northwind for this?" — see transcript t05). The competitor here is inertia plus data gravity, not a better product.

## Their strengths (acknowledge, don't fight)

- **One bill, one vendor, no onboarding.** Adds to an existing contract; no new security review in many cases.
- **Data gravity in their favour.** The customer's data is already in Northwind's cloud, so "keep it where it is" is an easy story.
- **Inherited residency & compliance.** Rides on the cloud provider's regions and certifications.
- **Credits to spend.** Committed cloud spend makes the marginal cost feel like zero.

## Their weaknesses (where deals turn)

- **Bundled, not specialised.** Models are a feature of a platform, not the platform. Governance around model choice is generic; frontier capability and model-specific tooling lag a focused provider.
- **Lock-in deepens.** Every workload added to the bundle raises switching cost and weakens the customer's renewal leverage.
- **Generic model-risk tooling.** Version pinning, change notification, and eval support are thin — painful for a real model-risk function.
- **Roadmap isn't theirs.** Capabilities follow the cloud provider's priorities, not the customer's.
- **"Good enough" ceiling.** Fine until the use case needs the best model or genuine governance.

## How Corvus wins

- **Neutralise data gravity.** Corvus **Private Deployment (VPC)** runs *inside the customer's own cloud boundary* — including a Northwind estate — so "but our data lives here" no longer favours the incumbent. Same data locality, better model and governance.
- **Reframe "one bill" as "lock-in."** Consolidation feels efficient until renewal; a specialised provider preserves negotiating leverage and best-of-breed capability.
- **Lead with governance.** Version pinning, change control, audit export, eval tooling — the model-risk story Northwind's bundle can't match.
- **Compete on capability** where the use case is hard enough that "good enough" isn't.

## Traps to set (discovery questions that expose the gap)

- "When the bundled model changes under you, what's your model-risk team's position on validating and pinning a version?"
- "If you consolidate everything onto Northwind, what does that do to your leverage at renewal?"
- "Is the bundled AI actually best-of-breed for this use case, or just the nearest option?"

## Landmines (where Corvus is exposed)

- Deep existing Northwind commitment or credits the customer is motivated to burn.
- A platform/cloud team whose mandate *is* consolidation — they'll resist a new vendor on principle.
- A board-level Northwind relationship driving the agenda over the project team's preference (t05).
- Use cases where "good enough" genuinely is, and no real governance requirement exists — differentiators matter less; compete on capability and specific fit.

## One-line positioning

*"Northwind's AI is the convenient default that happens to be in your cloud. Corvus deploys into that same cloud, gives you a better model and the governance your risk team actually needs, and doesn't cost you your leverage at renewal."*
