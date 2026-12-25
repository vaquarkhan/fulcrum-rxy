variable "aws_profile" {
  description = "AWS CLI profile for the dev account. Read from your local AWS config; never stored in this repo."
  type        = string
}

variable "allowed_account_ids" {
  description = "Your 12-digit AWS account id. Put yours in terraform.tfvars (git-ignored). Never commit account numbers."
  type        = list(string)
  validation {
    condition     = length(var.allowed_account_ids) > 0 && alltrue([for a in var.allowed_account_ids : can(regex("^[0-9]{12}$", a))])
    error_message = "Provide at least one 12-digit account id."
  }
}

variable "region" {
  description = "Region for the run. No default: set it in terraform.tfvars (git-ignored)."
  type        = string
  validation {
    condition     = can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.region))
    error_message = "Use a region code, for example the one in your AWS CLI profile."
  }
}

variable "instance_type" {
  description = "Runner size (8 vCPUs or more recommended). No default: set it in terraform.tfvars."
  type        = string
}

variable "max_runtime_minutes" {
  description = "Hard stop for the runner."
  type        = number
  default     = 150
}

variable "run_args" {
  description = "Arguments for harness/run_experiment.py."
  type        = string
  default     = "--requests 3000 --concurrency 16 --repeats 3"
}

variable "bundle_path" {
  description = "Local path of the zip produced by aws/make_bundle.py."
  type        = string
  default     = "../../../../results/aws/fulcrum-proof.zip"
}
