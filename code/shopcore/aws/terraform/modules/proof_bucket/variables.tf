variable "name_prefix" {
  description = "Bucket name prefix; a random suffix is appended so names never collide."
  type        = string
  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{2,40}$", var.name_prefix))
    error_message = "Use 3-41 lowercase letters, digits or hyphens."
  }
}

variable "expire_after_days" {
  description = "Days after which bundle and results objects are deleted."
  type        = number
  default     = 7
  validation {
    condition     = var.expire_after_days >= 1 && var.expire_after_days <= 90
    error_message = "Between 1 and 90 days."
  }
}

variable "kms_key_arn" {
  description = "Optional customer-managed KMS key; null uses SSE-S3 (AES256)."
  type        = string
  default     = null
}

variable "force_destroy" {
  description = "Allow terraform destroy to delete a non-empty bucket (results are temporary by design)."
  type        = bool
  default     = true
}

variable "tags" {
  description = "Extra tags."
  type        = map(string)
  default     = {}
}
