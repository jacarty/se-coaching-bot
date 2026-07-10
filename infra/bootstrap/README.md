# Bootstrap: the Terraform state backend

This root creates one thing: the S3 bucket that holds the state for `../`.

## Why it is separate, and why its state is local

A backend must exist before Terraform can write state to it. A root cannot
provision its own backend. The standard resolution is to split the bucket into
its own root with local state, run it once, then point every other root at the
bucket it made.

The local state file here is not precious. The bucket is the only resource; if
the state is lost, `terraform import` recovers it in one command. The bucket
itself carries `prevent_destroy`, because state is the one artefact that cannot
be rebuilt from code.

This root is applied from a workstation, never from CI. It is the single
deliberate exception to the "CI owns apply" rule; everything else in `infra/`
goes through `.github/workflows/terraform.yml`.

## One-time procedure

```bash
cd infra/bootstrap
export AWS_PROFILE=<your-sso-profile>
aws sso login --profile "$AWS_PROFILE"

terraform init
terraform apply
```

Take the `state_bucket` output; it looks like
`se-coaching-bot-tfstate-a1b2c3`. The suffix is random, generated once, and
stable thereafter. Paste that literal into the `bucket` argument in
`../backend.tf`, then commit that change.

The suffix exists because S3 bucket names share one global namespace. The usual
trick, suffixing with the account id, is unavailable: this repository is public
and no real account identifier may be committed. A random string carries no
information about the account.

Then initialise the main root against it:

```bash
cd ..
terraform init
```

## Teardown

`prevent_destroy` blocks `terraform destroy` by design. To genuinely remove the
backend: empty the bucket (including all object versions), remove the
`lifecycle` block, then destroy. Do this only when the project is finished.
