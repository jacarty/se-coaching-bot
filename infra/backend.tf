terraform {
  backend "s3" {
    # REPLACE with the `state_bucket` output from `bootstrap/`. The random
    # suffix carries no account information, so the literal is safe to commit.
    bucket = "se-coaching-bot-tfstate"
    key    = "infra/terraform.tfstate"
    region = "eu-west-1"

    encrypt = true

    # S3-native state locking (GA in Terraform 1.11). A conditional PutObject
    # writes a .tflock object beside the state; DynamoDB is not involved.
    # `dynamodb_table` is deprecated and slated for removal, so it is absent.
    use_lockfile = true
  }
}
