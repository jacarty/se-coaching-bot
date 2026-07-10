data "aws_caller_identity" "current" {}

# Resolves the embedding model ARN once, for both the KB configuration and the
# scoped bedrock:InvokeModel policy in iam.tf.
data "aws_bedrock_foundation_model" "embedding" {
  model_id = var.embedding_model_id
}

locals {
  # Globally-unique, reproducible corpus bucket name (account-scoped suffix).
  # Computed at apply time, so the account id never appears in a committed file.
  corpus_bucket_name = "${var.name_prefix}-kb-corpus-${data.aws_caller_identity.current.account_id}"
}
