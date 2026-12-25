terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }

  # Local state by default (the stack is temporary). For a team, use a remote backend:
  # copy backend.hcl.example to backend.hcl, fill it in, and run
  #   terraform init -backend-config=backend.hcl
  # after switching the line below to: backend "s3" {}
}
