# --- Configuration plane -----------------------------------------------------
#
# The application discovers its configuration here, not from a .env file. Two
# consequences worth stating plainly:
#
#   1. The KB id is never copied by hand. It flows from the resource attribute
#      into the parameter in the same apply that creates the KB, so it cannot
#      drift from the KB that actually exists.
#   2. The model id is a deployment decision under version control. Changing it
#      is a pull request against variables.tf, reviewed and applied; not an edit
#      to an untracked file on somebody's laptop.
#
# Standard (not Advanced) tier: free, 4KB, ample for identifiers. These are
# configuration, not secrets; secrets live in Secrets Manager (secrets.tf).

resource "aws_ssm_parameter" "kb_id" {
  name        = "${var.ssm_prefix}/kb-id"
  description = "Bedrock Knowledge Base id. Written by Terraform; read by the engine at startup."
  type        = "String"
  value       = aws_bedrockagent_knowledge_base.kb.id
}

resource "aws_ssm_parameter" "data_source_id" {
  name        = "${var.ssm_prefix}/data-source-id"
  description = "KB data source id, for triggering ingestion syncs."
  type        = "String"
  value       = aws_bedrockagent_data_source.kb.data_source_id
}

resource "aws_ssm_parameter" "corpus_bucket" {
  name        = "${var.ssm_prefix}/corpus-bucket"
  description = "Corpus S3 bucket. The ingestion workflow syncs content/kb/ to its kb/ prefix."
  type        = "String"
  value       = aws_s3_bucket.corpus.bucket
}

resource "aws_ssm_parameter" "embedding_model_id" {
  name        = "${var.ssm_prefix}/embedding-model-id"
  description = "Embedding model backing the KB. Informational for the engine; the KB owns the real binding."
  type        = "String"
  value       = var.embedding_model_id
}

resource "aws_ssm_parameter" "inference_model_id" {
  name        = "${var.ssm_prefix}/inference-model-id"
  description = "Bedrock model or inference profile the engine calls for drafting."
  type        = "String"
  value       = var.inference_model_id
}
