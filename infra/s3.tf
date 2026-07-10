# Corpus bucket. Only the kb/ prefix is ever synced here or read by the KB.
resource "aws_s3_bucket" "corpus" {
  bucket = "${var.name_prefix}-kb-corpus"

  # Terraform may empty this bucket in order to destroy it. That is safe here
  # in a way it would not be in production: the corpus is not source data. It is
  # a projection of content/kb/, rebuilt in full by a single run of the ingest
  # job. Nothing is lost that is not one workflow_dispatch away from returning.
  #
  # Without this, `terraform destroy` fails on a non-empty bucket, and the
  # teardown workflow cannot complete unattended.
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "corpus" {
  bucket                  = aws_s3_bucket.corpus.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# No versioning. Object versions protect against losing something irreplaceable;
# nothing here is. A bad sync is corrected by fixing content/kb/ and re-running
# ingest, which is faster than restoring a version and leaves the repository as
# the single source of truth for what the corpus contains.
#
# Note for the current bucket, which was created with versioning enabled: S3 has
# no operation to remove a versioning configuration, so deleting this resource
# leaves the live bucket versioned until it is destroyed. force_destroy above
# clears the versions when that happens.

resource "aws_s3_bucket_server_side_encryption_configuration" "corpus" {
  bucket = aws_s3_bucket.corpus.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
