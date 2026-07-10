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

resource "aws_secretsmanager_secret" "slack_bot_token" {
  name        = "${var.name_prefix}/slack-bot-token"
  description = "Slack bot token (xoxb-). Value populated out of band; see infra/README.md."

  # Short window so a mistaken destroy can be undone, but a deliberate teardown
  # is not blocked for 30 days.
  recovery_window_in_days = 7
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

  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "slack_signing_secret" {
  secret_id     = aws_secretsmanager_secret.slack_signing_secret.id
  secret_string = "PLACEHOLDER_SET_OUT_OF_BAND"

  lifecycle {
    ignore_changes = [secret_string]
  }
}
