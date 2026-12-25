output "bucket" {
  description = "Private bucket; results/results.tgz appears here when the run finishes."
  value       = module.bucket.id
}

output "instance_id" {
  description = "Runner instance (terminates itself when done)."
  value       = module.runner.instance_id
}

output "fetch_results" {
  description = "Command to download the results."
  value       = "aws s3 cp s3://${module.bucket.id}/results/results.tgz results/aws/results.tgz --profile ${var.aws_profile} --region ${var.region}"
}
