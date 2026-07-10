resource "aws_bedrockagent_knowledge_base" "kb" {
  name     = "${var.name_prefix}-kb"
  role_arn = aws_iam_role.kb.arn

  knowledge_base_configuration {
    type = "VECTOR"

    vector_knowledge_base_configuration {
      embedding_model_arn = data.aws_bedrock_foundation_model.embedding.model_arn

      embedding_model_configuration {
        bedrock_embedding_model_configuration {
          dimensions          = var.embedding_dimension
          embedding_data_type = "FLOAT32"
        }
      }
    }
  }

  # NEW BLOCK; review. Shape taken from the shipped provider schema:
  # s3_vectors_configuration takes index_arn only (the index ARN embeds the
  # vector bucket). If `terraform plan` rejects the block name or wants the
  # bucket too, the fallbacks are `s3vectors_configuration` and/or adding
  # `vector_bucket_arn = aws_s3vectors_vector_bucket.kb.vector_bucket_arn`.
  storage_configuration {
    type = "S3_VECTORS"

    s3_vectors_configuration {
      index_arn = aws_s3vectors_index.kb.index_arn
    }
  }

  depends_on = [time_sleep.wait_for_iam]
}

resource "aws_bedrockagent_data_source" "kb" {
  knowledge_base_id = aws_bedrockagent_knowledge_base.kb.id
  name              = "${var.name_prefix}-kb-corpus"

  data_source_configuration {
    type = "S3"

    s3_configuration {
      bucket_arn = aws_s3_bucket.corpus.arn
      # Ingestion boundary at the data-source level; the IAM read scope in
      # iam.tf is the enforcing control behind it.
      inclusion_prefixes = [var.kb_prefix]
    }
  }

  # "structure-aware" here means NONE chunking over pre-split, section-sized
  # files: Bedrock embeds each kb/ file whole. Do the splitting upstream in the
  # content pack, not in Bedrock.
  vector_ingestion_configuration {
    chunking_configuration {
      chunking_strategy = "NONE"
    }
  }

  # On teardown, delete the vectors this data source produced.
  data_deletion_policy = "DELETE"
}
