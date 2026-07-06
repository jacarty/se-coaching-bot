# Battlecard — Lumenar

**Archetype:** frontier-lab premium API. The best-known name, strong benchmarks, premium price, limited deployment flexibility. Fictional; models the pure-API-lab competitive shape.

## How they show up

The customer's technical team has often already tried Lumenar's API and likes the model. Lumenar leads with capability and brand; a champion who's played with it over a weekend may arrive pre-sold on the model quality. The deal is frequently won or lost on everything *around* the model.

## Their strengths (acknowledge, don't fight)

- Top-tier model quality and mindshare; "nobody got fired for picking Lumenar."
- Excellent developer experience and documentation.
- Fast feature cadence.

## Their weaknesses (where deals turn)

- **Deployment rigidity:** multi-tenant API is effectively the only option; no true single-tenant/VPC story. Hard blocker for buyers who can't send regulated data to a shared endpoint.
- **Data-residency gaps:** limited or no jurisdiction pinning.
- **Commercial opacity:** premium per-token pricing, rate limits that bite at production scale, and little flexibility on terms for mid-market commitments.
- **Governance as an afterthought:** thin audit/export, limited model-risk tooling — painful for a customer with a real model-risk function.

## How Corvus wins

- Reframe the evaluation from *model benchmark* to *production-and-governance fit*: "the model matters, but what does your security review make of a multi-tenant-only deployment?"
- Lead with **Private Deployment / In-Region Dedicated** where data control is a criterion — Lumenar often can't match it.
- Compete on **total commercial picture** (tiered models, committed-use, dedicated capacity pricing) against premium per-token.
- Surface governance: audit export to SIEM, model-version pinning, eval tooling.

## Traps to set (discovery questions that expose the gap)

- "When your security team reviews a vendor, what's their position on multi-tenant processing of regulated data?"
- "At production volume, what happens to your unit economics and rate limits?"
- "Does model-risk need to pin and validate a model version before it changes under you?"

## Landmines (where Corvus is exposed)

- A pure benchmark bake-off on a narrow task Lumenar's flagship happens to top.
- A champion emotionally attached to the Lumenar brand — don't attack the model, redirect to production reality.
- Greenfield teams with no regulatory constraint and no governance function — Corvus's differentiators matter less; compete on commercials and mixed-tier cost.

## One-line positioning

*"Lumenar has a superb model you can only rent one way. Corvus gives you frontier-class capability you can actually deploy inside your own boundary, govern, and afford at scale."*
