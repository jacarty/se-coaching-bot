# Battlecard — Foundry Open

**Archetype:** open-weights / self-host. The customer's own engineers run open models on their own infrastructure. Maximum control, lowest apparent unit cost, highest operational burden. Fictional; models the "we'll just run it ourselves" competitive shape — where the competitor is the customer's own build team.

## How they show up

Championed from inside engineering, not sold. Appears where there's a strong ML/platform team, a cost-conscious CFO, or an IP-protective culture with air-gap instincts (see transcripts t04 and t06 — the "very Draycott" build-it-ourselves faction). The pitch is emotional as much as technical: *control, independence, no vendor between us and our data.* Rarely a formal competitor; almost always the shadow option of "do it in-house."

## Their strengths (acknowledge, don't fight)

- **Total data control.** Nothing leaves the building; the strongest possible residency and IP story.
- **No per-token vendor cost.** Unit economics look unbeatable on a spreadsheet.
- **Air-gap possible.** Deployable with no external dependency at all.
- **Full customisation.** Fine-tune and modify freely; no vendor lock-in.

## Their weaknesses (where deals turn)

- **TCO is wildly understated.** The "free" model ignores GPUs, MLOps headcount, evaluation, guardrails, security hardening, patching, and upgrades — often several engineers' full-time work.
- **Capability gap.** Self-hostable open weights trail the frontier; the gap widens every release cycle, and keeping pace is *their* job now.
- **Everything becomes their problem.** Guardrails, red-teaming, injection defence, audit, model updates, scaling — all in-house, all ongoing, none supported.
- **Opportunity cost.** Every engineer running inference infrastructure is an engineer not building product.
- **No SLA, no support.** When it breaks at 2am, there's no one to call.

## How Corvus wins

- **Reframe "free" as total cost of ownership.** Get the fully-loaded number on the table — GPUs + MLOps salaries + eval + security — against a committed-use rate card. The spreadsheet flips more often than the customer expects.
- **Offer the middle path.** Corvus **Private Deployment (VPC)** and **In-Region Dedicated** give most of the control and data-residency benefit *without* the operational burden — data stays in their boundary, Corvus runs the software. This is the killer move: it collapses the false choice between "control" and "managed."
- **Frontier capability they can't self-host.** Access to the Corvus-1 Apex tier without a research team to maintain it.
- **Governance built-in.** Guardrails, audit, version control, and eval tooling out of the box versus build-your-own-everything.

## Traps to set (discovery questions that expose the gap)

- "What's your fully-loaded cost per million tokens once you count GPUs, the MLOps team, evaluation, and security hardening?"
- "When it's self-hosted, who owns guardrails, red-teaming, injection defence, and model updates — and is that their whole job?"
- "How do you plan to keep pace with frontier capability release-over-release with an internal team?"

## Landmines (where Corvus is exposed)

- A genuinely world-class ML platform team for whom the ops burden is real capability, not cost — differentiators shrink; compete on capability and time-to-value, don't insult the build.
- Control/IP as a hard non-negotiable (Draycott's air-gap instinct) — meet it with Private Deployment rather than arguing against it.
- A cost-obsessed buyer who refuses to count operational cost — make the TCO visible, but some won't listen.
- A use case a small open model genuinely handles well — don't oversell Apex where Lite-class capability suffices.

## One-line positioning

*"Foundry Open gives you total control and hands you a second full-time job. Corvus Private Deployment keeps your data in your own boundary and gives you frontier capability and governance — without turning your engineers into an inference-ops team."*
