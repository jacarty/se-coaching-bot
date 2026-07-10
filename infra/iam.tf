# --- KB service role: trust ---

data "aws_iam_policy_document" "kb_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["bedrock.amazonaws.com"]
    }

    # Confused-deputy guard: only this account, and only Bedrock KBs, may
    # assume the role.
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }

    condition {
      test     = "ArnLike"
      variable = "aws:SourceArn"
      values   = ["arn:aws:bedrock:${var.region}:${data.aws_caller_identity.current.account_id}:knowledge-base/*"]
    }
  }
}

resource "aws_iam_role" "kb" {
  name               = "${var.name_prefix}-kb-role"
  assume_role_policy = data.aws_iam_policy_document.kb_assume.json
  description        = "Least-privilege service role for the se-coaching-bot Bedrock KB (JAM-291)."
}

# --- S3 read: THE ingestion boundary. kb/ prefix only. eval/ and fixtures/ are
#     unreachable because no statement grants them. This is the acceptance
#     criterion, enforced at the IAM level rather than by convention. ---

data "aws_iam_policy_document" "kb_s3_read" {
  statement {
    sid       = "ListCorpusKbPrefixOnly"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.corpus.arn]

    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["${var.kb_prefix}*"]
    }
  }

  statement {
    sid       = "GetObjectsUnderKbPrefixOnly"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.corpus.arn}/${var.kb_prefix}*"]
  }
}

resource "aws_iam_role_policy" "kb_s3_read" {
  name   = "${var.name_prefix}-kb-s3-read"
  role   = aws_iam_role.kb.id
  policy = data.aws_iam_policy_document.kb_s3_read.json
}

# --- S3 Vectors read/write, scoped to this vector bucket + index ---

data "aws_iam_policy_document" "kb_s3vectors" {
  statement {
    actions = [
      "s3vectors:GetVectors",
      "s3vectors:PutVectors",
      "s3vectors:DeleteVectors",
      "s3vectors:QueryVectors",
      "s3vectors:ListVectors",
      "s3vectors:GetIndex",
      "s3vectors:ListIndexes",
    ]
    resources = [
      aws_s3vectors_vector_bucket.kb.vector_bucket_arn,
      aws_s3vectors_index.kb.index_arn,
    ]
  }
}

resource "aws_iam_role_policy" "kb_s3vectors" {
  name   = "${var.name_prefix}-kb-s3vectors"
  role   = aws_iam_role.kb.id
  policy = data.aws_iam_policy_document.kb_s3vectors.json
}

# --- Bedrock InvokeModel, scoped to the one embedding model ARN ---

data "aws_iam_policy_document" "kb_bedrock" {
  statement {
    actions   = ["bedrock:InvokeModel"]
    resources = [data.aws_bedrock_foundation_model.embedding.model_arn]
  }
}

resource "aws_iam_role_policy" "kb_bedrock" {
  name   = "${var.name_prefix}-kb-bedrock"
  role   = aws_iam_role.kb.id
  policy = data.aws_iam_policy_document.kb_bedrock.json
}

# --- IAM propagation race: give the inline policies time to become effective
#     before the KB is created, or KB creation can fail against a role that
#     "cannot yet" read S3/Bedrock. This is the Terraform equivalent of the
#     10s sleep in the reference boto3 script. ---

resource "time_sleep" "wait_for_iam" {
  depends_on = [
    aws_iam_role_policy.kb_s3_read,
    aws_iam_role_policy.kb_s3vectors,
    aws_iam_role_policy.kb_bedrock,
  ]
  create_duration = "20s"
}
