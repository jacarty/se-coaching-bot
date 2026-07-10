variable "region" {
  description = "AWS region for all resources."
  type        = string
  default     = "eu-west-1"
}

variable "name_prefix" {
  description = "Prefix for resource names."
  type        = string
  default     = "se-coach"
}

variable "kb_prefix" {
  description = <<-EOT
    The ONLY S3 key prefix the KB may read. content/kb/ in the repo syncs to
    s3://<bucket>/kb/; eval/ and fixtures/ never enter the bucket. Changing this
    changes the ingestion boundary, so treat it as a security-relevant value.
  EOT
  type        = string
  default     = "kb/"
}

variable "ssm_prefix" {
  description = "SSM Parameter Store namespace for application configuration."
  type        = string
  default     = "/se-coach"
}

variable "embedding_model_id" {
  description = "Bedrock embedding model id, used by the Knowledge Base."
  type        = string
  default     = "amazon.titan-embed-text-v2:0"
}

variable "embedding_dimension" {
  description = "Embedding dimension; must match the model AND the vector index. Titan v2 default is 1024."
  type        = number
  default     = 1024
}

variable "inference_model_id" {
  description = <<-EOT
    Bedrock model id (or inference profile id) the engine calls for drafting.
    Not a provisioned resource: it is a deployment decision, versioned here in
    HCL and published to SSM for the application to read. Changing it is a pull
    request, not an edit to somebody's .env.
  EOT
  type        = string
  default     = "global.anthropic.claude-sonnet-4-6"
}
