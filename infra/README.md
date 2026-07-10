# Infra: retrieval substrate, config plane, and least-privilege IAM

Terraform for the KB and the configuration around it: an S3 corpus bucket, an S3
Vectors store, a Bedrock Knowledge Base over it, a least-privilege service role,
and the SSM/Secrets Manager parameters the engine reads at startup. Region
`eu-west-1`.

Tracked under JAM-291 (KB and IAM) and its CI/CD sibling (state backend,
pipeline, ingestion).

## Who applies what

| Root | State | Applied by | Why |
|------|-------|-----------|-----|
| `bootstrap/` | local | a workstation, once | Creates the state bucket; cannot store state in a bucket that does not exist |
| `.` (this root) | S3, native lock | GitHub Actions on merge to `main` | Merge is the approval |

`terraform plan` runs locally against SSO for iteration. `terraform apply`
against this root is CI's job. The split exists so that what is deployed is
always what is on `main`, and never what happened to be in someone's working
directory.

## The ingestion boundary (the security control)

Only the `kb/` prefix is readable by the KB. `content/kb/` in the repo syncs to
`s3://<bucket>/kb/`; `content/eval/` (ground truth) and `content/fixtures/`
(injection, PII) never enter this bucket.

Three layers, in descending order of how much they actually matter:

1. **IAM.** `s3:GetObject` is granted on `<bucket>/kb/*` only; `s3:ListBucket` is
   conditioned on `s3:prefix = kb/*`. Nothing grants any other prefix. Were a
   stray object uploaded to `eval/`, the KB role could not read it. This absence
   is the control.
2. **Data source.** `inclusion_prefixes = ["kb/"]` on the Bedrock data source.
3. **Workflow.** `ingest.yml` syncs from `content/kb/` explicitly and asserts
   that neither forbidden subtree lives beneath it.

Layers 2 and 3 are convention. Layer 1 is enforcement. See `content/schema.md`
§5 for why this matters: the eval harness grading against material it can
retrieve is a rigged evaluation, and the injection fixtures entering the
retrieval path is an attack the project performs on itself.

## Configuration, not `.env`

The engine reads its configuration from SSM Parameter Store under `/se-coach`:

| Parameter | Source | Notes |
|-----------|--------|-------|
| `kb-id` | `aws_bedrockagent_knowledge_base.kb.id` | Never hand-copied; cannot drift from the KB that exists |
| `data-source-id` | resource attribute | Consumed by `ingest.yml` |
| `corpus-bucket` | resource attribute | Consumed by `ingest.yml` |
| `embedding-model-id` | `var.embedding_model_id` | Informational; the KB owns the real binding |
| `inference-model-id` | `var.inference_model_id` | A deployment decision under version control |

Slack credentials live in Secrets Manager at `se-coach/slack-bot-token` and
`se-coach/slack-signing-secret`. Terraform creates the containers and never the
contents: a secret passed through Terraform is a secret written in plaintext
into state. `ignore_changes` on `secret_string` means the out-of-band value
survives the next apply.

Populate them once:

```bash
aws secretsmanager put-secret-value \
  --secret-id se-coach/slack-bot-token --secret-string 'xoxb-...'

aws secretsmanager put-secret-value \
  --secret-id se-coach/slack-signing-secret --secret-string '...'
```

`.env` remains only as a local-development escape hatch, behind an explicit
`SE_COACH_LOCAL=1`. It is not the deployment mechanism, and `.env.example`
documents that and nothing more.

## Security scanning

The Terraform workflow lints for correctness (`fmt`, `validate`, `tflint`) and
stops there. It runs no IaC security scanner of its own.

Coverage comes from Wiz instead, at two points:

- **Pre-merge**, via Wiz VCS scanning on the repository, which inspects the
  Terraform in a pull request before it is applied.
- **Post-deploy**, via Wiz's continuous scanning of the AWS account, which sees
  the resources as they actually exist rather than as the configuration claims
  they will.

The second is the stronger signal. A configuration scanner reasons about intent;
an account scanner observes fact, including drift, out-of-band changes, and
anything created outside this repository. Duplicating that with a scanner in CI
would add a third opinion without adding a third piece of evidence.

## Runbook

First time, once, from a workstation:

```bash
cd infra/bootstrap && terraform init && terraform apply
# copy the state_bucket output into the bucket literal in ../backend.tf, commit
```

Thereafter, everything is a pull request. Open one touching `infra/**`; the plan
appears as a comment. Merge it; CI applies. Push a change under `content/kb/**`;
`ingest.yml` syncs the corpus and runs an ingestion job to completion.

To iterate locally without applying:

```bash
cd infra
export AWS_PROFILE=<your-sso-profile>
aws sso login --profile "$AWS_PROFILE"
terraform init && terraform plan
```

## Operational notes

- **Destroy ordering.** `terraform destroy` removes the KB before the index,
  vector bucket, and role (reverse dependency order), which is what S3 Vectors
  requires; tearing the store out from under an in-flight KB delete deadlocks
  it. KB deletion is asynchronous, so an occasional re-run of `destroy` may be
  needed if a delete is still in flight.
- **Provider version.** Pinned `~> 6.27`; the KB `S3_VECTORS` storage block is
  newer than the rest of the provider.
- **Terraform version.** Floor of 1.11, where S3-native state locking
  (`use_lockfile`) is GA. `dynamodb_table` is deprecated and is not used.
- **IAM propagation.** `time_sleep.wait_for_iam` holds 20s between the inline
  policies and KB creation. Without it, KB creation intermittently fails against
  a role whose policies have not yet become effective.
- **The vector index is immutable.** `non_filterable_metadata_keys`, `dimension`,
  and `distance_metric` cannot change after creation; editing any of them
  replaces the index and forces a full re-sync.

## Security scanning

There is no IaC security scanner in `terraform.yml`. `tflint` runs there, but it
checks correctness and idiom, not posture. That is deliberate, and the coverage
comes from two places outside the workflow:

- **Deployed resources** are scanned continuously by Wiz, which is connected to
  this AWS account. Anything that reaches `main` and gets applied is assessed
  against the account's posture policies; misconfiguration surfaces there rather
  than in a pipeline step.
- **Pre-merge**, Wiz VCS scanning on the repository covers the configuration
  before it is applied, which is the window a pipeline scanner would otherwise
  occupy.

Adding a second scanner to the workflow would duplicate that coverage and, given
the author's employment, would be an inappropriate tool choice regardless of its
technical merits. The gap a reviewer might expect to find here is closed; it is
just closed somewhere else.

## Deliberate omissions

No vector-bucket resource policy. It is on-theme for a security repository, but
as a pure-Allow policy it adds a grant rather than a restriction, and a
Deny-based version risks locking the account out of its own store. Least
privilege sits on the identity side, where the acceptance criterion puts it.

The CI role is broadly trusted and broadly permissioned; it predates this
project and is shared across repositories. That is a real weakness and it is
recorded as one. Scoping it to `repo:jacarty/se-coaching-bot:*` with a
permissions boundary on the IAM actions is the correct fix, and is deferred
rather than forgotten.
