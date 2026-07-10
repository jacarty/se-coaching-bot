# Retained for the confused-deputy conditions in iam.tf (aws:SourceAccount,
# aws:SourceArn), which need the account id at apply time. It no longer builds
# any resource name: bucket names in this root carry no account suffix, so that
# nothing in a public repository has to be redacted or explained.
data "aws_caller_identity" "current" {}

# Resolves the embedding model ARN once, for both the KB configuration and the
# scoped bedrock:InvokeModel policy in iam.tf.
data "aws_bedrock_foundation_model" "embedding" {
  model_id = var.embedding_model_id
}
