terraform {
  backend "s3" {
    # No account-id suffix: this file is committed and the repository is public.
    # No random suffix either, since the name is short, specific, and plausibly
    # unclaimed. If `terraform init` reports BucketAlreadyExists, someone else
    # holds it in the global namespace; append `-eu-west-1` and re-bootstrap.
    bucket = "se-coach-tfstate"
    key    = "infra/terraform.tfstate"
    region = "eu-west-1"

    encrypt = true

    # S3-native state locking (GA in Terraform 1.11). A conditional PutObject
    # writes a .tflock object beside the state; DynamoDB is not involved.
    # `dynamodb_table` is deprecated and slated for removal, so it is absent.
    use_lockfile = true
  }
}
