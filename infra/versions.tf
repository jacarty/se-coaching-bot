terraform {
  # 1.11 is the floor: S3-native state locking (`use_lockfile`) is GA there.
  required_version = ">= 1.11"

  required_providers {
    aws = {
      source = "hashicorp/aws"
      # S3 Vectors resources need >= 6.24; the KB S3_VECTORS storage block
      # landed a few minors later (~6.27). Confirm the s3_vectors_configuration
      # argument names in knowledge_base.tf against the version you resolve.
      version = "~> 6.27"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.12"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.7"
    }
  }
}

provider "aws" {
  region = var.region

  # No profile, no credentials here. They are ambient:
  #   CI    -> the OIDC role assumed by the workflow
  #   local -> AWS_PROFILE / SSO, for `plan` only
  # `terraform apply` against this root is CI's job; see
  # .github/workflows/terraform.yml.
  default_tags {
    tags = {
      Project   = "se-coaching-bot"
      Issue     = "JAM-291"
      ManagedBy = "Terraform"
    }
  }
}
