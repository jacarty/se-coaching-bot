# Objection Handling — SE Coaching Corpus

The corpus `/objection` retrieves from. Objections grouped by theme; each carries the underlying concern, a response approach (not a script), the supporting Corvus fact to reach for, and the trap to avoid. Coaching principle: **meet the real objection underneath the stated one** — the surface objection is often a proxy for an unspoken concern.

Retrieval note: pair each response with the relevant `vendor/` fact and, where a competitor is named, the matching `competitors/` battlecard.

---

## Theme: Security & data

**"We can't send our data to a third-party AI service."**
- *Underlying concern:* multi-tenant processing of regulated/sensitive data; CISO won't sign.
- *Approach:* don't defend Managed API — reframe to deployment choice. Private Deployment (VPC) runs inside their own cloud boundary; data never leaves.
- *Reach for:* `corvus-deployment-models.md` (Private Deployment), `corvus-security-governance.md` (data handling).
- *Avoid:* insisting zero-retention on Managed API is "just as safe" — it may clear the bar technically but loses the CISO emotionally.

**"How do we know you won't train on our data?"**
- *Underlying concern:* IP leakage, competitive exposure.
- *Approach:* state the no-training commitment plainly, offer it contractually, point to zero-retention and the assurance programme.
- *Reach for:* security-governance (data handling, assurance).

**"Our security review takes months and kills most vendors."**
- *Underlying concern:* Paper Process pain (and a test of whether you'll survive it).
- *Approach:* welcome it; offer evidence pack (SOC 2, ISO 27001, pen-test support) up front to compress the timeline; get security review started in parallel with the technical eval, not after.
- *Reach for:* security-governance (assurance), and coach the deal to start Paper Process early (see MEDDPICC rubric — Paper Process).

## Theme: Cost & commercial

**"Lumenar/the API route looks cheaper per token."**
- *Underlying concern:* unit-cost comparison without the full picture.
- *Approach:* move from unit price to total commercial picture — mixed-tier routing (Lite for volume, Apex for hard problems), committed-use discounting, and dedicated-capacity pricing at scale. Rate limits and premium pricing bite at production volume.
- *Reach for:* `lumenar-battlecard.md`, `corvus-overview.md` (commercial model).

**"We can run open weights ourselves for free."**
- *Underlying concern:* cost, plus a control instinct.
- *Approach:* surface fully-loaded TCO (GPUs, MLOps headcount, eval, security, upgrades) against committed-use; offer Private Deployment as the control-without-burden middle path.
- *Reach for:* `foundry-open-battlecard.md`, deployment-models (Private Deployment).

## Theme: Capability

**"Is your model actually as good as the frontier labs?"**
- *Underlying concern:* fear of settling for second-best.
- *Approach:* concede the benchmark-brag battle isn't the point; compete on production-and-governance fit and on capability *sufficient for their use case*. Offer a POC on their own data — real task beats benchmark.
- *Avoid:* a narrow benchmark bake-off on a task a competitor's flagship happens to top.

## Theme: Deployment & lock-in

**"We're already on Northwind's cloud, why not just use theirs?"**
- *Underlying concern:* consolidation convenience, data gravity.
- *Approach:* Private Deployment runs *inside* their Northwind estate — same data locality, better model and governance — while consolidation quietly erodes renewal leverage.
- *Reach for:* `northwind-battlecard.md`, deployment-models.

**"What if we want to leave later?"**
- *Underlying concern:* lock-in.
- *Approach:* single API across tiers, standard interfaces, data stays theirs; contrast with the deepening lock-in of a bundled hyperscaler estate.

## Theme: Trust & support

**"You're smaller than the big names — what if you're not around / can't support us?"**
- *Underlying concern:* vendor risk.
- *Approach:* dedicated support model, SLAs on Private/Dedicated, assurance programme; contrast the no-SLA reality of the self-host alternative they may also be weighing.

---

## Meta-coaching

The assistant should, where the transcript shows it, name the *pattern* behind repeated objections — e.g. every objection tracing back to the CISO signals an unmet security-review need and an EB/Champion gap, not five separate objections. Handling objections one-by-one when they share a root is a common SE failure the bot should catch.
