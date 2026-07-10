# --- S3 Vectors: new provider resources; review closely ---

resource "aws_s3vectors_vector_bucket" "kb" {
  vector_bucket_name = "${var.name_prefix}-vectors"

  # Let destroy remove indexes/vectors so the bucket can be torn down. The KB
  # must still be deleted first; see the destroy-ordering note in README.md.
  force_destroy = true
}

resource "aws_s3vectors_index" "kb" {
  index_name         = "${var.name_prefix}-kb"
  vector_bucket_name = aws_s3vectors_vector_bucket.kb.vector_bucket_name
  data_type          = "float32"
  dimension          = var.embedding_dimension
  distance_metric    = "cosine"

  # CRITICAL and IMMUTABLE. Bedrock stores the full chunk text under
  # AMAZON_BEDROCK_TEXT, which exceeds the 2048-byte filterable cap; both keys
  # MUST be non-filterable or every ingestion record fails with
  # "Filterable metadata must have at most 2048 bytes". This list (and
  # dimension/metric) cannot be changed after creation: editing it forces a new
  # index and a full KB re-sync.
  metadata_configuration {
    non_filterable_metadata_keys = [
      "AMAZON_BEDROCK_TEXT",
      "AMAZON_BEDROCK_METADATA",
    ]
  }
}
