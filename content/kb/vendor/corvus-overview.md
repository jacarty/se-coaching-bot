# Corvus AI — Vendor Overview

Fictional enterprise LLM-platform provider. This file gives the assistant the ground truth about what "we" sell, so `/objection`, `/position`, and `/demo-plan` stay accurate. All details invented.

## What Corvus is

An enterprise platform built around the **Corvus-1** model family, sold to organisations that need frontier-class language capability *and* the deployment, security, and governance controls a regulated or IP-sensitive enterprise requires. Corvus competes on the combination — capability that's close enough to the frontier, wrapped in controls the pure-API labs treat as an afterthought.

## Model family

| Model | Positioning | Typical use |
|---|---|---|
| Corvus-1 Apex | Highest capability | Complex reasoning, agentic workflows, high-stakes drafting |
| Corvus-1 Core | Balanced cost/capability | The workhorse for most production traffic |
| Corvus-1 Lite | Low-latency, low-cost | High-volume classification, routing, extraction |

All three share one API surface and one governance layer, so customers mix tiers per workload without re-integrating.

## Deployment models (the differentiator)

1. **Managed API** — Corvus-hosted multi-tenant endpoint. Fastest to start; **zero-retention option** so prompts and completions are not stored or used for training.
2. **Private Deployment (VPC)** — dedicated single-tenant instance inside the customer's cloud boundary. Data never leaves their environment; Corvus manages the software.
3. **In-Region Dedicated** — pinned to a named jurisdiction (UK, EU) for data-residency commitments.

The deployment story is usually what wins regulated deals: the customer can adopt frontier-class capability without accepting multi-tenant data handling they can't govern.

## Security & governance posture

- **Data handling:** zero-retention mode; no training on customer data under any tier; per-workspace data isolation.
- **Access & audit:** SSO/SAML, SCIM provisioning, role-based access control, full request-level audit logging exportable to the customer's SIEM.
- **Guardrails:** configurable input/output filtering, PII handling controls, and prompt-injection screening available as platform features (note: customers with strict requirements often want to layer their own — see positioning).
- **Governance:** model-version pinning, change notifications, and evaluation tooling so model-risk teams can validate behaviour before and after updates.
- **Assurance:** SOC 2 Type II, ISO 27001, and an AI-management-system programme; supports customer-led security review and penetration testing.

## Commercial model

- Committed-use agreements with tiered rate cards by model and deployment.
- Volume discounting against annual commitment; POC credits to de-risk evaluation.
- Private/dedicated deployments priced on capacity rather than per-token.

## Where Corvus is genuinely strong

- Regulated buyers who need data-residency and single-tenant deployment.
- Organisations with an existing model-risk / governance function that will scrutinise the platform.
- Mixed-tier workloads where cost control matters (route cheap traffic to Lite, reserve Apex for hard problems).

## Where Corvus has to work harder (be honest in-deal)

- Against Lumenar on raw brand and benchmark bragging rights.
- Against Northwind when the customer is "all-in" on one hyperscaler and wants one bill.
- Against Foundry Open when the customer has strong ML engineering and treats control-at-all-costs as the goal.

The assistant should never oversell. Coaching value comes from meeting the real objection, not deflecting it.
