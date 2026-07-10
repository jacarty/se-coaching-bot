# --- Secrets -----------------------------------------------------------------
#
# Terraform creates the containers and never the contents. A secret value passed
# through Terraform is a secret written in plaintext into state, and state is a
# file in an S3 bucket that several principals can read. The value is therefore
# populated out of band, once, and `ignore_changes` stops Terraform from
# reverting it on the next apply.
#
# What Terraform does own is the ARN, which is what IAM needs in order to scope
# the engine's read permission to exactly these two secrets and nothing else.
#
# Both secrets delete immediately, with no recovery window. A non-zero window
# reserves the secret NAME for that many days, so a destroy followed by an apply
# fails with "already scheduled for deletion". This project is torn down and
# rebuilt on demand, which makes the recovery window a trap rather than a safety
# net; and what it would guard are two Slack credentials, reissuable from the
# Slack console in under a minute. In production this setting would be wrong.
# Here the default is.

resource "aws_secretsmanager_secret" "slack_bot_token" {
  name        = "${var.name_prefix}/slack-bot-token"
  description = "Slack bot token (xoxb-). Value populated out of band; see infra/README.md."

  recovery_window_in_days = 0
}

resource "aws_secretsmanager_secret_version" "slack_bot_token" {
  secret_id = aws_secretsmanager_secret.slack_bot_token.id

  # Placeholder only. Overwritten out of band; never read back by Terraform.
  secret_string = "PLACEHOLDER_SET_OUT_OF_BAND"

  lifecycle {
    ignore_changes = [secret_string]
  }
}

resource "aws_secretsmanager_secret" "slack_signing_secret" {
  name        = "${var.name_prefix}/slack-signing-secret"
  description = "Slack signing secret, used by the gateway's request verification. Value populated out of band."

  recovery_window_in_days = 0
}

resource "aws_secretsmanager_secret_version" "slack_signing_secret" {
  secret_id     = aws_secretsmanager_secret.slack_signing_secret.id
  secret_string = "PLACEHOLDER_SET_OUT_OF_BAND"

  lifecycle {
    ignore_changes = [secret_string]
  }
}
