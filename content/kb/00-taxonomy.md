# Knowledge Base Taxonomy — SE Coaching Corpus

This is the map for the synthetic corpus the assistant retrieves from. Everything here is fictional but modelled on how enterprise LLM-platform sales actually run. No real company, product, price, or claim appears anywhere in this pack.

## The world

**Vendor (the SE sells this):** Corvus AI — a fictional enterprise LLM-platform provider. Frontier models plus enterprise deployment, security, and governance controls. Sells into regulated and data-sensitive enterprises.

**Competitors (the SE coaches against these):**
- **Lumenar** — frontier-lab premium-API archetype. Best-known model quality, premium price, limited deployment flexibility.
- **Northwind Cloud AI** — hyperscaler-native archetype. Models bundled into an existing cloud estate; convenient, sticky, less specialised.
- **Foundry Open** — open-weights / self-host archetype. Maximum control and low unit cost, high operational burden.

**Customers (the SE runs deals into these):**
| Customer | Vertical | Shape |
|---|---|---|
| Meridian Bank | Banking (PRA/FCA-regulated UK retail/commercial) | Heavy governance, data-residency, model-risk scrutiny |
| Ashworth Mutual | Insurance (UK mutual, life & GI) | Actuarial + claims use cases, strong compliance function |
| Thornbury Retail Group | Retail (UK omnichannel) | Speed-to-value, seasonal pressure, cost-sensitive |
| Draycott Industries | Manufacturing (UK industrial/precision) | Engineering-led, IP-protective, air-gap instincts |

## Corpus structure

```
kb/
  00-taxonomy.md              ← this file
  vendor/
    corvus-overview.md            ← what Corvus is, model family, posture
    corvus-deployment-models.md   ← the three deployment models in detail
    corvus-security-governance.md ← security/governance in security-review depth
  competitors/
    lumenar-battlecard.md         ← premium-API archetype
    northwind-battlecard.md       ← hyperscaler-native archetype
    foundry-open-battlecard.md    ← open-weights / self-host archetype
  objections/
    objection-handling.md         ← objections by theme → response + supporting fact
  positioning/
    competitive-positioning.md    ← value pillars + situation→positioning
  demo/
    demo-planning.md              ← demo plan from MEDDPICC state, per persona/vertical
```

The MEDDPICC rubric is deliberately **not** in this corpus. It lives at `content/policy/meddpicc-rubric.md` and is loaded into the model's system channel as trusted engine policy, never retrieved. See `content/schema.md` §5 for why the split is security-relevant.

## Skill → corpus mapping

The assistant routes natural-language requests to skills; there is no command syntax.

| Skill | Corpus it retrieves from |
|---|---|
| Qualification (MEDDPICC scoring) | none — the rubric is engine policy (`content/policy/`), applied to the deal context in the request |
| Objection handling | `objections/` + `vendor/` + relevant `competitors/` |
| Competitive positioning | `competitors/` battlecards + `positioning/` |
| Demo planning | `vendor/` capabilities + `demo/` |

## Conventions

- **Fictional-but-real:** details mirror genuine enterprise-AI deal mechanics (deployment model, data retention, model-risk review, POC→production, eval/benchmarking, commercial structure). Names, numbers, and claims are invented.
- **No real frameworks as ground truth in the coaching content.** Regulatory realism stays at the level of a customer's stated concern ("our model-risk team needs..."), never a citable standard used as the corpus backbone.
- **MEDDPICC is the spine.** The rubric (`content/policy/meddpicc-rubric.md`, outside this corpus) is the single source of truth for what each element means and what counts as covered vs a gap.