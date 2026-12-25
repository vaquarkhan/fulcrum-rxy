# Dev environment: one proof bucket + one runner in the account's default VPC.
# Credentials come from your AWS CLI profile (var.aws_profile) or the environment, never from files here.

provider "aws" {
  region  = var.region
  profile = var.aws_profile

  # Refuse to run against any account that is not explicitly allowed (prevents a wrong-profile apply).
  allowed_account_ids = var.allowed_account_ids

  default_tags {
    tags = {
      project     = "fulcrum-shopcore-proof"
      environment = "dev"
      managed-by  = "terraform"
      lifetime    = "temporary"
    }
  }
}

data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
  filter {
    name   = "default-for-az"
    values = ["true"]
  }
}

module "bucket" {
  source            = "../../modules/proof_bucket"
  name_prefix       = "fulcrum-proof"
  expire_after_days = 7
}

resource "aws_s3_object" "bundle" {
  bucket = module.bucket.id
  key    = "bundle/fulcrum-proof.zip"
  source = var.bundle_path
  etag   = filemd5(var.bundle_path)
}

module "runner" {
  source              = "../../modules/runner"
  name_prefix         = "fulcrum-proof-runner"
  region              = var.region
  bucket_name         = module.bucket.id
  bucket_arn          = module.bucket.arn
  vpc_id              = data.aws_vpc.default.id
  subnet_id           = data.aws_subnets.default.ids[0]
  instance_type       = var.instance_type
  max_runtime_minutes = var.max_runtime_minutes
  run_args            = var.run_args

  depends_on = [aws_s3_object.bundle]
}
