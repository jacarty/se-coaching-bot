# Infra: retrieval substrate, config plane, and least-privilege IAM

Terraform for the KB and the configuration around it: an S3 corpus bucket, an S3
Vectors store, a Bedrock Knowledge Base over it, a least-privilege service role,
and the SSM/Secrets Manager parameters the engine reads at startup. Region
`eu-west-1`.

## Who applies what

| Root | State | Applied by | Why |
|------|-------|-----------|-----|
| `bootstrap/` | local | a workstation, once | Creates the state bucket; cannot store state in a bucket that does not exist |
| `.` (this root) | S3, native lock | GitHub Actions on merge to `main`; see the runbook for changes applied by hand | Merge is the approval |

`terraform plan` runs locally against SSO for iteration. `terraform apply`
for routine changes to this root is CI's job, on `main`. The split exists so that
what is deployed is what is on `main`, and not what happened to be in someone's
working directory. The few changes applied by hand are listed in the runbook.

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
§7 for why this matters: the eval harness grading against material it can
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

Slack credentials live in Secrets Manager at `se-coaching-bot/slack-bot-token` and
`se-coaching-bot/slack-signing-secret`. Terraform creates the containers and never the
contents: a secret passed through Terraform is a secret written in plaintext
into state. `ignore_changes` on `secret_string` means the out-of-band value
survives the next apply.

Populate them once:

```bash
aws secretsmanager put-secret-value \
  --secret-id se-coaching-bot/slack-bot-token --secret-string 'xoxb-...'

aws secretsmanager put-secret-value \
  --secret-id se-coaching-bot/slack-signing-secret --secret-string '...'
```

`.env` remains only as a local-development escape hatch, behind an explicit
`SE_COACH_LOCAL=1`. It is not the deployment mechanism, and `.env.example`
documents that and nothing more.

## Naming

Every resource takes the `se-coach` prefix, and none takes a suffix:

```
se-coach-tfstate            state bucket (infra/bootstrap)
se-coach-kb-corpus          corpus bucket
se-coach-vectors            S3 Vectors bucket
se-coach-kb                 S3 Vectors index
se-coach-kb-role            KB service role
se-coach/slack-bot-token    secret
/se-coach/kb-id             SSM parameter
```

The customary account-id suffix on globally-namespaced bucket names is absent
because this repository is public and no real account identifier may be
committed. Two of these names are therefore a bet on the global namespace rather
than a guarantee; `BucketAlreadyExists` at apply time is the tell, and appending
`-eu-west-1` is the fix.

## Runbook

First time, once, from a workstation:

```bash
cd infra/bootstrap && terraform init && terraform apply
# creates s3://se-coach-tfstate, already named in ../backend.tf
```

Thereafter, everything is a pull request. Open one; CI checks format, validity
and lint, and builds the Lambda artefacts. Merge it; CI plans and applies, then
syncs the corpus and runs an ingestion job to completion. `workflow_dispatch` on
`CI` from `main` re-runs every job, evals included, but does not apply.

To iterate locally without applying:

```bash
./scripts/build_lambda.sh
cd infra
terraform init && terraform plan
```

CI deploys code, layer, published parameters and corpus. Apply changes to IAM
roles, the API, the knowledge base, secrets or the queue from a workstation,
before merging them. Changing `inference_model_id` counts as an IAM change,
because the worker's policy names the model.

To tear everything down, either run it from a workstation:

```bash
./scripts/build_lambda.sh
cd infra
terraform init && terraform destroy
```

or use the `Destroy` workflow, which is kept disabled:

1. Create a temporary IAM role with the same trust policy as the CI role.
   Attach `AdministratorAccess` for the run: a teardown reads and writes the
   state bucket, refreshes every resource and then deletes it.
2. Save its ARN as the repository secret `AWS_DESTROY_ROLE_ARN`.
3. Enable the workflow, run it from `main` and type `se-coaching-bot` when it
   asks.
4. Disable the workflow, then delete the secret and the role.

Either way removes this root, not `bootstrap/`. Deleting the state bucket while
these resources exist orphans them, so the state bucket goes last, by hand, and
only when the project is finished.

## Operational notes

- **Destroy ordering.** `terraform destroy` removes the KB before the index,
  vector bucket, and role (reverse dependency order), which is what S3 Vectors
  requires; tearing the store out from under an in-flight KB delete deadlocks
  it. KB deletion is asynchronous, so ordering the API calls is not the same as
  ordering their effects: an index delete can be rejected because the KB that
  references it is still going. `destroy.yml` retries three times at sixty-second
  intervals, which is what a destroy's idempotence is for.
- **Disposability is deliberate and asymmetric.** The corpus bucket carries
  `force_destroy` and no versioning; it is a projection of `content/kb/` and one
  ingest run rebuilds it. The secrets carry `recovery_window_in_days = 0`,
  because a non-zero window reserves the secret *name* and the next apply then
  fails with "already scheduled for deletion". The state bucket carries
  `prevent_destroy` and versioning, because it is the one artefact that cannot
  be rebuilt from code. These are opposite settings for opposite reasons, and in
  production the first two would be wrong.
- **Provider version.** Constrained to `~> 6.27` and locked in
  `.terraform.lock.hcl`; run `terraform init -upgrade` to move it. The KB
  `S3_VECTORS` storage block is newer than the rest of the provider.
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

The CI role belongs to this repository alone, accepts sign-in from `main` only,
and covers routine deploys, ingestion and evals. It has no IAM write actions, so
it needs no permissions boundary; the cost is that IAM changes are applied by
hand.
