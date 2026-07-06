# Corvus AI — Deployment Models (Detail)

Deeper than the overview: what each deployment model actually is, the data flow, when it fits, and which objections it answers. Feeds `/demo-plan` and `/objection`. All fictional.

The deployment model is usually the deciding factor in a regulated deal — capability is table stakes, but *where and how* the data is processed is what the security review turns on. Match the model to the customer's constraint, don't sell the highest tier by default.

## Managed API (multi-tenant, Corvus-hosted)

- **What it is:** the customer calls a Corvus-hosted endpoint. Fastest path to production; no infrastructure to run.
- **Data flow:** prompts and completions traverse Corvus's multi-tenant service. **Zero-retention mode** means they are not stored or used for training; per-workspace isolation separates tenants.
- **Fits:** lower-sensitivity workloads, fast pilots, teams without strict residency requirements, high-volume workloads where operational simplicity matters.
- **Answers the objection:** "we need to move fast" / "we don't want to run infrastructure."
- **Where it struggles:** a CISO who won't accept *any* multi-tenant processing of regulated data — move them to Private Deployment rather than arguing.

## Private Deployment — VPC (single-tenant, in customer's cloud)

- **What it is:** a dedicated, single-tenant Corvus instance deployed **inside the customer's own cloud boundary**. Corvus manages the software; the customer owns the environment.
- **Data flow:** data never leaves the customer's cloud account. No multi-tenant surface. Egress controllable by the customer's own network policy.
- **Fits:** regulated buyers (banking, insurance), IP-sensitive manufacturers, anyone whose security review balks at multi-tenant. **This is the model that neutralises both the hyperscaler-incumbent "our data is already here" argument and the open-source "nothing leaves the building" argument** — it runs in their boundary *and* removes the operational burden.
- **Answers the objection:** "data can't leave our environment" / "we'd have to build it ourselves to keep control."
- **Where it struggles:** customers wanting zero vendor relationship at all (true air-gap zealots) — see In-Region Dedicated / offline options.

## In-Region Dedicated (jurisdiction-pinned)

- **What it is:** dedicated capacity pinned to a named jurisdiction (UK, EU), for explicit data-residency commitments.
- **Data flow:** processing is contractually and technically bound to the named region.
- **Fits:** customers with hard residency obligations (regulated data that must stay in-country), public-sector-adjacent buyers, and multinationals managing cross-border data rules.
- **Answers the objection:** "our regulator requires the data stays in the UK/EU."
- **Where it struggles:** cost-sensitive buyers for whom residency isn't a real requirement — don't over-spec.

## Choosing the model (coaching guidance)

| Customer signal | Point them at |
|---|---|
| "Move fast, low sensitivity" | Managed API + zero-retention |
| "Data can't leave our environment" | Private Deployment (VPC) |
| "Must stay in-country for the regulator" | In-Region Dedicated |
| "We're thinking of self-hosting for control" | Private Deployment (reframes build-vs-buy) |
| "We're already all-in on one cloud" | Private Deployment into that cloud |

The assistant should map the *stated constraint* to the model, and flag when a customer is over- or under-specifying (e.g. asking for air-gap when Managed API with zero-retention would clear their actual requirement, or accepting Managed API when their security review will later demand single-tenant).
