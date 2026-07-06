# Competitive Positioning — SE Coaching Corpus

The corpus `/position` retrieves from. Pulls the three battlecards up into a single positioning frame: the Corvus value pillars, how to lead per competitor, and how to translate a discovered situation into a positioning line. All fictional.

Retrieval note: `/position` should combine this file with the specific `competitors/*-battlecard.md` when a competitor is named.

---

## The three value pillars (what Corvus always comes back to)

1. **Frontier-class capability you can deploy where you need it.** Not the loudest benchmark, but capable enough — and uniquely flexible on *where* it runs.
2. **Governance built for a model-risk function.** Version pinning, change control, audit export, eval tooling — treated as first-class, not bolted on.
3. **Commercials that survive production.** Mixed-tier routing and committed-use, versus premium per-token or deepening bundle lock-in.

Every positioning line ladders back to one or more of these.

## Positioning by competitor (the one-line frame)

- **vs Lumenar (premium API):** *"A superb model you can only rent one way, versus frontier-class capability you can deploy in your own boundary, govern, and afford at scale."* Lead with **pillar 1 (deployment flexibility)** and **pillar 3**.
- **vs Northwind (hyperscaler bundle):** *"The convenient default in your cloud, versus a better model and real governance that still runs in that same cloud — without costing you renewal leverage."* Lead with **pillar 2 (governance)** and the lock-in reframe.
- **vs Foundry Open (self-host):** *"Total control plus a second full-time job, versus control-in-your-boundary without the inference-ops burden."* Lead with the **Private Deployment middle path** and **pillar 3 (TCO)**.

## Situation → positioning (discovery drives the line)

| What you discovered | Positioning to lead with |
|---|---|
| CISO blocks multi-tenant | Private Deployment; pillar 1 |
| Strong model-risk function | Governance tooling; pillar 2 |
| Cost scrutiny at scale | Mixed-tier + committed-use; pillar 3 |
| Already on one hyperscaler | Deploy into their cloud; lock-in reframe |
| Build-it-ourselves faction | Control-without-burden middle path |
| Residency/regulator constraint | In-Region Dedicated; pillar 1 |

## Positioning discipline (coaching)

- **Position against the customer's actual alternative, including "do nothing" and "build it."** The most common real competitor is inertia; the assistant should not assume a named vendor is the only threat.
- **Don't attack a model the champion loves** — redirect to production reality (deployment, governance, cost) where Corvus is differentiated.
- **Lead with the pillar the discovery earned**, not a generic pitch. If the transcript shows a governance-heavy buyer, opening on price is a miss.
- **Tie positioning to a MEDDPICC gap where possible** — e.g. weak Decision Criteria is an opening to *shape* criteria toward Corvus's strengths (deployment, governance) before a competitor sets them.

## The trap-question bank (consolidated)

- "What's your security team's position on multi-tenant processing of regulated data?" (exposes Lumenar / Northwind bundle)
- "When the model changes under you, what does model-risk require?" (exposes bundle + API)
- "What's your fully-loaded cost per million tokens including ops?" (exposes self-host)
- "If you consolidate on one cloud, what happens to your renewal leverage?" (exposes Northwind)
- "If you don't choose anyone, what's the fallback?" (exposes do-nothing)
