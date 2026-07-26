output "corpus_bucket" {
  description = "Corpus S3 bucket; the ingestion workflow syncs content/kb/ to s3://<bucket>/kb/."
  value       = aws_s3_bucket.corpus.bucket
}

output "vector_bucket_arn" {
  description = "S3 Vectors bucket ARN."
  value       = aws_s3vectors_vector_bucket.kb.vector_bucket_arn
}

output "vector_index_arn" {
  description = "S3 Vectors index ARN."
  value       = aws_s3vectors_index.kb.index_arn
}

output "kb_role_arn" {
  description = "KB service role ARN."
  value       = aws_iam_role.kb.arn
}

output "knowledge_base_id" {
  description = "Bedrock Knowledge Base id. Also published to SSM; the engine reads it from there."
  value       = aws_bedrockagent_knowledge_base.kb.id
}

output "data_source_id" {
  description = "KB data source id, consumed by the ingestion workflow."
  value       = aws_bedrockagent_data_source.kb.data_source_id
}

output "ssm_prefix" {
  description = "SSM namespace holding the application configuration."
  value       = var.ssm_prefix
}

output "worker_failure_queue_url" {
  description = "Worker on-failure destination. Used to verify Case 3 handling by hand (JAM-293)."
  value       = aws_sqs_queue.worker_failures.url
}
