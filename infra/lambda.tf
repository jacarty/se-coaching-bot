# --- Compute: receiver + worker ----------------------------------------------
#
# Two Lambdas, zip-packaged on the managed python3.13 runtime; no containers.
# The receiver is the public front door and is deliberately starved: it can
# verify a signature, post an acknowledgement, and invoke the worker, and
# nothing else. The worker is the engine and holds the Bedrock/KB/SSM reach.
# The asymmetry between the two role policies below IS the security boundary
# described in JAM-62; a leaked receiver credential cannot touch the model,
# the KB, or the corpus.
#
# A third function, the reaper, lives in reaper.tf. It is post-failure only and
# carries the narrowest role in the project.
#
# Packaging: archive_file zips whatever is on disk at plan time, so
# scripts/build_lambda.sh MUST run before terraform plan/apply, locally and in
# CI. It stages the worker package (handler + se_coach + bundled policy
# rubric) into build/worker_src/ and the pydantic layer into build/layer/.
# The receiver zips straight from src/receiver/: stdlib only, no staging.
# infra/build/ is gitignored.

locals {
  receiver_name = "${var.name_prefix}-receiver"
  worker_name   = "${var.name_prefix}-worker"
}

# --- Packaging ---

data "archive_file" "receiver" {
  type        = "zip"
  source_dir  = "${path.module}/../src/receiver"
  output_path = "${path.module}/build/receiver.zip"
}

data "archive_file" "worker" {
  type        = "zip"
  source_dir  = "${path.module}/build/worker_src"
  output_path = "${path.module}/build/worker.zip"
}

# The deps layer (pydantic), staged by the same script. Zip root must contain
# python/; the script guarantees it.
data "archive_file" "layer" {
  type        = "zip"
  source_dir  = "${path.module}/build/layer"
  output_path = "${path.module}/build/layer.zip"
}

resource "aws_lambda_layer_version" "deps" {
  layer_name          = "${var.name_prefix}-deps"
  filename            = data.archive_file.layer.output_path
  source_code_hash    = data.archive_file.layer.output_base64sha256
  compatible_runtimes = ["python3.13"]
  description         = "Worker dependencies (pydantic); built by scripts/build_lambda.sh"
}

# --- Log groups: declared, not implied, so retention is set and destroy is
#     clean. Neither role carries logs:CreateLogGroup for the same reason. ---

resource "aws_cloudwatch_log_group" "receiver" {
  name              = "/aws/lambda/${local.receiver_name}"
  retention_in_days = 14
}

resource "aws_cloudwatch_log_group" "worker" {
  name              = "/aws/lambda/${local.worker_name}"
  retention_in_days = 14
}

# --- Shared trust policy ---

data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

# --- Receiver role: deliberately starved ---
#
# Logs on its own group; read on BOTH Slack secrets (it verifies signatures
# and posts the acknowledgement); invoke on the worker ARN alone. The absence
# of Bedrock, KB, SSM, and S3 statements is the control, not an omission.

resource "aws_iam_role" "receiver" {
  name               = "${var.name_prefix}-receiver-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
  description        = "Front-door role: signature verify, ack, async invoke. No engine access (JAM-62)."
}

data "aws_iam_policy_document" "receiver" {
  statement {
    sid = "LogsOwnGroupOnly"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["${aws_cloudwatch_log_group.receiver.arn}:*"]
  }

  statement {
    sid     = "ReadBothSlackSecrets"
    actions = ["secretsmanager:GetSecretValue"]
    resources = [
      aws_secretsmanager_secret.slack_bot_token.arn,
      aws_secretsmanager_secret.slack_signing_secret.arn,
    ]
  }

  statement {
    sid     = "InvokeWorkerOnly"
    actions = ["lambda:InvokeFunction"]
    # Built from the name rather than read from the resource, so a new worker
    # build does not also mark this policy as changed.
    resources = ["arn:aws:lambda:${var.region}:${data.aws_caller_identity.current.account_id}:function:${local.worker_name}"]
  }
}

resource "aws_iam_role_policy" "receiver" {
  name   = "${var.name_prefix}-receiver"
  role   = aws_iam_role.receiver.id
  policy = data.aws_iam_policy_document.receiver.json
}

# --- Worker role: the engine's reach ---
#
# Bedrock invoke (inference profile plus the foundation-model leg the profile
# fans out to; scoping to the profile ARN alone throws AccessDenied at invoke
# time on cross-region profiles), KB retrieve, SSM config namespace, and the
# bot token. The signing secret is receiver-only: the worker never sees an
# inbound signature, so the two secret-read statements differ by exactly one
# ARN, on purpose.

resource "aws_iam_role" "worker" {
  name               = "${var.name_prefix}-worker-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
  description        = "Engine role: Bedrock, KB retrieve, SSM config, bot token (JAM-62)."
}

data "aws_iam_policy_document" "worker" {
  statement {
    sid = "LogsOwnGroupOnly"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["${aws_cloudwatch_log_group.worker.arn}:*"]
  }

  statement {
    sid     = "BedrockInvokeInferenceProfile"
    actions = ["bedrock:InvokeModel"]
    resources = [
      "arn:aws:bedrock:${var.region}:${data.aws_caller_identity.current.account_id}:inference-profile/${var.inference_model_id}",
      "arn:aws:bedrock:*::foundation-model/*",
    ]
  }

  statement {
    sid       = "KbRetrieveOnly"
    actions   = ["bedrock:Retrieve"]
    resources = [aws_bedrockagent_knowledge_base.kb.arn]
  }

  statement {
    sid = "SsmConfigNamespace"
    actions = [
      "ssm:GetParameter",
      "ssm:GetParameters",
    ]
    resources = [
      "arn:aws:ssm:${var.region}:${data.aws_caller_identity.current.account_id}:parameter${var.ssm_prefix}/*",
    ]
  }

  statement {
    sid       = "ReadBotTokenOnly"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_secretsmanager_secret.slack_bot_token.arn]
  }

  # Destination delivery runs as the SOURCE function's execution role, not as
  # the Lambda service. Without this grant the on-failure wiring in reaper.tf
  # fails silently: the invocation still fails, the destination still exists,
  # and nothing is ever delivered, with no error on the worker's own logs to
  # say why. The one permission in this policy that is about giving up rather
  # than about doing work (JAM-293).
  statement {
    sid       = "SendToFailureQueueOnly"
    actions   = ["sqs:SendMessage"]
    resources = [aws_sqs_queue.worker_failures.arn]
  }
}

resource "aws_iam_role_policy" "worker" {
  name   = "${var.name_prefix}-worker"
  role   = aws_iam_role.worker.id
  policy = data.aws_iam_policy_document.worker.json
}

# --- Functions ---

resource "aws_lambda_function" "receiver" {
  function_name = local.receiver_name
  description   = "Public front door: verify Slack signature, ack, async-invoke the worker."

  role    = aws_iam_role.receiver.arn
  runtime = "python3.13"
  handler = "receiver.handler"

  filename         = data.archive_file.receiver.output_path
  source_code_hash = data.archive_file.receiver.output_base64sha256

  timeout     = 10
  memory_size = 256

  environment {
    variables = {
      SLACK_SIGNING_SECRET_ARN = aws_secretsmanager_secret.slack_signing_secret.arn
      SLACK_BOT_TOKEN_ARN      = aws_secretsmanager_secret.slack_bot_token.arn
      WORKER_FUNCTION_NAME     = local.worker_name
    }
  }

  depends_on = [aws_cloudwatch_log_group.receiver]
}

resource "aws_lambda_function" "worker" {
  function_name = local.worker_name
  description   = "Engine: retrieval, generation, MEDDPICC parse, in-thread reply."

  role    = aws_iam_role.worker.arn
  runtime = "python3.13"
  handler = "worker.handler"

  filename         = data.archive_file.worker.output_path
  source_code_hash = data.archive_file.worker.output_base64sha256

  timeout     = 300
  memory_size = 512

  # The pydantic layer from scripts/build_lambda.sh. Zip plus layer keeps one
  # deploy path; no container images.
  layers = [aws_lambda_layer_version.deps.arn]

  environment {
    variables = {
      SLACK_BOT_TOKEN_ARN = aws_secretsmanager_secret.slack_bot_token.arn
      SSM_PREFIX          = var.ssm_prefix
    }
  }

  depends_on = [aws_cloudwatch_log_group.worker]
}
