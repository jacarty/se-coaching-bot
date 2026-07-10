data "aws_caller_identity" "current" {}

# Resolves the embedding model ARN once, for both the KB configuration and the
# scoped bedrock:InvokeModel policy in iam.tf.
data "aws_bedrock_foundation_model" "embedding" {
  model_id = var.embedding_model_id
}
