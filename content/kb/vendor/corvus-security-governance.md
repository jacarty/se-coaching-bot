# Corvus AI — Security & Governance (Detail)

Deeper than the overview: the security and governance posture in the detail a customer's security review, CISO, and model-risk function will probe. Feeds `/objection` and the security narrative. All fictional.

The coaching point throughout: **don't oversell the platform's own controls.** Sophisticated regulated buyers expect to layer their own controls on top — meeting that expectation honestly wins more trust than claiming the platform does everything.

## Data handling

- **Zero-retention mode:** prompts and completions not stored or used for training under any tier.
- **No training on customer data**, ever, across all deployment models.
- **Per-workspace isolation:** logical separation between workspaces on Managed API; physical single-tenancy on Private Deployment.
- **Data classification support:** workspace-level tagging so customers can route sensitive workloads to Private Deployment and lower-sensitivity ones to Managed API.

## Access & identity

- **SSO/SAML** and **SCIM** provisioning for lifecycle management.
- **Role-based access control** at workspace and action level.
- **Audit logging** at request granularity, **exportable to the customer's SIEM** (Splunk, etc.) — the detail model-risk and security-ops teams ask for.

## Guardrails (and the honest boundary)

- Platform offers configurable **input/output filtering**, **PII handling controls**, and **prompt-injection screening** as features.
- **Coaching honesty:** customers with strict requirements often want to run *their own* gateway — their own redaction, their own RBAC mapping, their own injection defence, their own audit — in front of or alongside the platform's. Corvus supports this rather than insisting its controls are sufficient. (This mirrors exactly the reference-implementation thesis: the platform is a commodity substrate; the customer's own security layer is the differentiator. Meet the buyer who thinks the same way.)

## Model risk & governance

- **Model-version pinning:** customers can pin a validated version and are not force-migrated.
- **Change notification** ahead of new versions, with a validation window.
- **Evaluation tooling** so model-risk teams can benchmark behaviour before and after a change — critical for regulated buyers who must evidence model validation to a regulator.

## Assurance & certifications

- **SOC 2 Type II**, **ISO 27001**, and an **AI-management-system programme**.
- Supports **customer-led security review, questionnaires, and penetration testing** — no "trust us," evidence provided.

## Shared responsibility (set expectations early)

| Corvus owns | Customer owns |
|---|---|
| Platform security, model hosting, patching, platform guardrail features | Their own data classification, their RBAC policy, their acceptable-use, any bespoke gateway controls |
| Deployment software for Private/Dedicated | The cloud environment Private Deployment runs in |
| Version pinning + change notices | Deciding when to validate and adopt a new version |

## How the assistant should use this

For `/objection` on a security theme: retrieve the specific control that answers the stated concern, pair it with the honest shared-responsibility boundary, and — where the customer signals they'll layer their own controls — affirm that rather than deflect. Never claim the platform removes the customer's own security obligations.
