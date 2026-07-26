# --- Case 3: the failure the worker cannot report itself ----------------------
#
# The worker's try/finally resolves the eyes reaction for anything that happens
# inside its handler, so Cases 1 and 2 never reach this file. What it cannot
# resolve is a failure that happened before its handler was entered: an async
# delivery failure, an init error while the runtime imported the module, a
# concurrency throttle that exhausts Lambda's retries, or a timeout, which kills
# the container without running the finally block. In all of those the
# receiver's eyes sit on the user's message forever and the user believes the
# assistant is still working.
#
# The wiring: the worker's async invoke config routes abandoned invocations to
# an SQS queue; an event source mapping drains it into the reaper, which swaps
# the reaction and posts a generic apology. The apology comes from a second
# function precisely because the first one never ran.
#
# Note what this topology does NOT produce: duplicate apologies. The worker
# swallows its own exceptions and returns normally, so Lambda sees those
# invocations as successful and never routes them here. The queue only ever
# holds failures nobody has apologised for.

locals {
  reaper_name = "${var.name_prefix}-reaper"
}

# --- The failure queue ---
#
# Retention is deliberately short. An apology has a shelf life; one delivered a
# day after the user gave up and asked a colleague is worse than none, because
# it reopens a thread that had already closed. An hour is generous for a
# transient Slack or Lambda problem and stops well short of archaeology.
#
# Encryption is not ceremony here. The destination envelope carries the
# worker's original event, which includes the user's raw request text — and
# this is the one path in the system where that text has passed NO redaction,
# because the gateway never ran. The queue is therefore the only place outside
# Slack where unredacted user input comes to rest, which argues for SSE and for
# the short retention above independently of each other.

resource "aws_sqs_queue" "worker_failures" {
  name = "${var.name_prefix}-worker-failures"

  message_retention_seconds = 3600

  # Six times the reaper's timeout, per the AWS guidance for event source
  # mappings: a message must not become visible again while the reaper is still
  # working on it, or a slow invocation produces a duplicate apology.
  visibility_timeout_seconds = 180

  sqs_managed_sse_enabled = true

  # No redrive policy, and that is a decision rather than an omission. If the
  # reaper itself keeps failing, the message retries until the hour is up and
  # then expires. A parked queue behind this one would preserve an apology that
  # is by then far too stale to send, and the CloudWatch record of the original
  # failure survives regardless.
}

# --- Async invoke config on the worker ---
#
# maximum_event_age_in_seconds is the argument that matters most. Its default
# is six hours: without capping it, Lambda would keep retrying a throttled
# invocation most of the working day and the reaper would eventually apologise
# into a thread the user abandoned before lunch. Five minutes is roughly the
# point past which a coaching answer has no value anyway.
#
# Two retries is the default and worth keeping: a throttle or a transient
# delivery failure genuinely may clear, and an init error costs three fast
# failures rather than any real delay.

resource "aws_lambda_function_event_invoke_config" "worker" {
  function_name = aws_lambda_function.worker.function_name

  maximum_retry_attempts       = 2
  maximum_event_age_in_seconds = 300

  destination_config {
    on_failure {
      destination = aws_sqs_queue.worker_failures.arn
    }
  }
}

# --- Packaging ---
#
# Same shape as the receiver: stdlib plus the runtime's boto3, so it zips
# straight from src/reaper/ with no staging and no layer. If this ever needs
# scripts/build_lambda.sh, something that belongs in the worker has leaked into
# the post-failure path.

data "archive_file" "reaper" {
  type        = "zip"
  source_dir  = "${path.module}/../src/reaper"
  output_path = "${path.module}/build/reaper.zip"
}

resource "aws_cloudwatch_log_group" "reaper" {
  name              = "/aws/lambda/${local.reaper_name}"
  retention_in_days = 14
}

# --- Reaper role: the narrowest in the project ---
#
# Slack write access and the queue it drains. No Bedrock, no Knowledge Base, no
# SSM, no S3, no invoke on anything. By the time this function runs there is
# nothing left to compute, so there is nothing to grant; the asymmetry against
# the worker role in lambda.tf is the point, and a reviewer should be able to
# read the difference at a glance.

resource "aws_iam_role" "reaper" {
  name               = "${var.name_prefix}-reaper-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
  description        = "Post-failure role: drain the worker failure queue, apologise in Slack. No engine access (JAM-293)."
}

data "aws_iam_policy_document" "reaper" {
  statement {
    sid = "LogsOwnGroupOnly"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["${aws_cloudwatch_log_group.reaper.arn}:*"]
  }

  # The bot token alone. The signing secret is receiver-only; the reaper never
  # sees an inbound request, so it has no signature to verify.
  statement {
    sid       = "ReadBotTokenOnly"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_secretsmanager_secret.slack_bot_token.arn]
  }

  # The event source mapping polls as this role, so these three are what the
  # Lambda service needs on the queue. Notably absent: sqs:SendMessage. The
  # reaper consumes failures and cannot manufacture them.
  statement {
    sid = "DrainFailureQueueOnly"
    actions = [
      "sqs:ReceiveMessage",
      "sqs:DeleteMessage",
      "sqs:GetQueueAttributes",
    ]
    resources = [aws_sqs_queue.worker_failures.arn]
  }
}

resource "aws_iam_role_policy" "reaper" {
  name   = "${var.name_prefix}-reaper"
  role   = aws_iam_role.reaper.id
  policy = data.aws_iam_policy_document.reaper.json
}

# --- Function ---

resource "aws_lambda_function" "reaper" {
  function_name = local.reaper_name
  description   = "Post-failure apology: swaps the eyes for a cross and replies in-thread when the worker never ran."

  role    = aws_iam_role.reaper.arn
  runtime = "python3.13"
  handler = "reaper.handler"

  filename         = data.archive_file.reaper.output_path
  source_code_hash = data.archive_file.reaper.output_base64sha256

  # Three Slack calls with a bounded retry; 30s is ample. Deliberately far
  # below the worker's 300s, because nothing here waits on a model.
  timeout     = 30
  memory_size = 256

  environment {
    variables = {
      SLACK_BOT_TOKEN_ARN = aws_secretsmanager_secret.slack_bot_token.arn
    }
  }

  depends_on = [aws_cloudwatch_log_group.reaper]
}

# --- Event source mapping ---
#
# batch_size 1: these events are rare by construction, throughput is irrelevant,
# and a batch of one removes partial-batch-failure reporting from the handler
# entirely. One failed invocation is one apology.
#
# The depends_on is load-bearing rather than decorative. Creating a mapping
# against a role that cannot yet call ReceiveMessage fails at create time with a
# misleading InvalidParameterValueException about the execution role; Terraform
# does not infer the ordering from the policy document alone.

resource "aws_lambda_event_source_mapping" "reaper" {
  event_source_arn = aws_sqs_queue.worker_failures.arn
  function_name    = aws_lambda_function.reaper.arn
  batch_size       = 1
  enabled          = true

  depends_on = [aws_iam_role_policy.reaper]
}
