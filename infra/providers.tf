terraform {
  required_version = ">= 1.10"

  # Same state bucket as aws-ai-triage-agent, separate key.
  backend "s3" {
    bucket       = "triage-agent-tfstate-355750681084"
    key          = "aws-posture-scanner/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"

  default_tags {
    tags = {
      Project   = "aws-posture-scanner"
      ManagedBy = "terraform"
    }
  }
}

locals {
  name = "aws-posture-scanner"
}
