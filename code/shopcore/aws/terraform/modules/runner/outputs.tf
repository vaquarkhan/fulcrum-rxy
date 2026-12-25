output "instance_id" {
  description = "Runner instance id."
  value       = aws_instance.this.id
}

output "role_name" {
  description = "Instance role name (read bundle, write results)."
  value       = aws_iam_role.this.name
}

output "security_group_id" {
  description = "Security group with no inbound rules."
  value       = aws_security_group.this.id
}
