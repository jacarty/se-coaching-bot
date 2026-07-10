terraform {
  required_version = ">= 1.15"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.54"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
  }

  # Local state, deliberately. This root creates the bucket that every other
  # root uses as its backend; it cannot store its state in a bucket that does
  # not yet exist. See README.md.
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = "se-coaching-bot"
      Purpose   = "terraform-state-backend"
      ManagedBy = "Terraform"
    }
  }
}

variable "region" {
  description = "AWS region for the state bucket."
  type        = string
  default     = "eu-west-1"
}

# S3 bucket names are a global namespace. A random suffix avoids collision
# without embedding the account id, which must not appear in this public repo.
# The result is written to the `state_bucket` output; copy it into the literal
# in ../backend.tf. It is stable for the life of this state file.
resource "random_string" "suffix" {
  length  = 6
  lower   = true
  upper   = false
  numeric = true
  special = false
}

resource "aws_s3_bucket" "state" {
  bucket = "se-coaching-bot-tfstate"

  # Deliberately NOT force_destroy: state is the one thing you cannot rebuild
  # from code. Emptying it must be a conscious act.
  lifecycle {
    prevent_destroy = true
  }
}

# Versioning is not optional here. S3-native locking writes a .tflock object
# alongside the state; versioning is what makes a corrupted or truncated state
# recoverable.
resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = aws_s3_bucket.state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Deny any non-TLS access to state. State contains plaintext secrets by nature;
# this is the cheapest control that meaningfully reduces exposure.
data "aws_iam_policy_document" "state_tls_only" {
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [aws_s3_bucket.state.arn, "${aws_s3_bucket.state.arn}/*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "state" {
  bucket = aws_s3_bucket.state.id
  policy = data.aws_iam_policy_document.state_tls_only.json
}

output "state_bucket" {
  description = "Copy this literal into the bucket argument of ../backend.tf."
  value       = aws_s3_bucket.state.bucket
}
