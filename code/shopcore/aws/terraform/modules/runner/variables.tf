variable "name_prefix" {
  description = "Prefix for role, profile, security group and the instance Name tag."
  type        = string
}

variable "region" {
  description = "Region (passed to the AWS CLI on the instance)."
  type        = string
}

variable "bucket_name" {
  description = "Proof bucket name (from the proof_bucket module)."
  type        = string
}

variable "bucket_arn" {
  description = "Proof bucket ARN (from the proof_bucket module)."
  type        = string
}

variable "kms_key_arn" {
  description = "Optional KMS key used by the bucket and the root volume."
  type        = string
  default     = null
}

variable "vpc_id" {
  description = "VPC for the runner."
  type        = string
}

variable "subnet_id" {
  description = "Subnet for the runner; it needs a route to S3 (internet gateway, NAT or an S3 gateway endpoint)."
  type        = string
}

variable "associate_public_ip" {
  description = "Give the instance a public IP for outbound traffic (default VPC). Set false in a private subnet with NAT or VPC endpoints."
  type        = bool
  default     = true
}

variable "instance_type" {
  description = "Runner size, chosen by the caller. Every build runs on the same instance, so the comparison is fair."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]*\\.[a-z0-9]+$", var.instance_type))
    error_message = "Use an EC2 instance type name (family.size)."
  }
}

variable "root_volume_gb" {
  description = "Root volume size."
  type        = number
  default     = 30
}

variable "ami_ssm_parameter" {
  description = "Public SSM parameter that resolves to the latest Amazon Linux 2023 AMI."
  type        = string
  default     = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

variable "max_runtime_minutes" {
  description = "Hard stop: the instance powers off (and terminates) after this many minutes no matter what."
  type        = number
  default     = 150
  validation {
    condition     = var.max_runtime_minutes >= 20 && var.max_runtime_minutes <= 360
    error_message = "Between 20 and 360 minutes."
  }
}

variable "run_args" {
  description = "Arguments for harness/run_experiment.py on the runner."
  type        = string
  default     = "--requests 3000 --concurrency 16 --repeats 3"
  validation {
    condition     = can(regex("^[-a-z0-9 _]*$", var.run_args))
    error_message = "Only flags, numbers and build names are allowed."
  }
}

variable "tags" {
  description = "Extra tags."
  type        = map(string)
  default     = {}
}
