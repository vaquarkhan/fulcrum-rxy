# One short-lived EC2 runner: reads the bundle, runs the experiment on loopback, writes results,
# powers off (and, with shutdown behaviour "terminate", deletes itself).
# Least privilege: the instance role can read bundle/* and write results/* in ONE bucket, nothing else.
# Network: no inbound rules at all; outbound HTTPS/HTTP only (S3, OS packages). No SSH key. IMDSv2 only.

data "aws_ssm_parameter" "al2023" {
  name = var.ami_ssm_parameter
}

data "aws_iam_policy_document" "assume_ec2" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "this" {
  name_prefix          = "${var.name_prefix}-"
  assume_role_policy   = data.aws_iam_policy_document.assume_ec2.json
  max_session_duration = 3600
  tags                 = var.tags
}

data "aws_iam_policy_document" "bucket_only" {
  statement {
    sid       = "ReadBundle"
    actions   = ["s3:GetObject"]
    resources = ["${var.bucket_arn}/bundle/*"]
  }
  statement {
    sid       = "WriteResults"
    actions   = ["s3:PutObject"]
    resources = ["${var.bucket_arn}/results/*"]
  }
  dynamic "statement" {
    for_each = var.kms_key_arn == null ? [] : [var.kms_key_arn]
    content {
      sid       = "UseBucketKey"
      actions   = ["kms:Decrypt", "kms:GenerateDataKey"]
      resources = [statement.value]
    }
  }
}

resource "aws_iam_role_policy" "this" {
  name   = "proof-bucket-only"
  role   = aws_iam_role.this.id
  policy = data.aws_iam_policy_document.bucket_only.json
}

resource "aws_iam_instance_profile" "this" {
  name_prefix = "${var.name_prefix}-"
  role        = aws_iam_role.this.name
  tags        = var.tags
}

resource "aws_security_group" "this" {
  name_prefix = "${var.name_prefix}-"
  description = "Fulcrum proof runner: no inbound rules; outbound HTTPS and HTTP only"
  vpc_id      = var.vpc_id
  tags        = var.tags

  egress {
    description = "HTTPS to S3 and package repositories"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    description = "HTTP to OS package mirrors"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_instance" "this" {
  ami                                  = data.aws_ssm_parameter.al2023.value
  instance_type                        = var.instance_type
  subnet_id                            = var.subnet_id
  vpc_security_group_ids               = [aws_security_group.this.id]
  iam_instance_profile                 = aws_iam_instance_profile.this.name
  instance_initiated_shutdown_behavior = "terminate"
  associate_public_ip_address          = var.associate_public_ip # outbound only: there are no inbound rules
  monitoring                           = true
  ebs_optimized                        = true

  metadata_options {
    http_tokens                 = "required"
    http_endpoint               = "enabled"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_size           = var.root_volume_gb
    volume_type           = "gp3"
    encrypted             = true
    kms_key_id            = var.kms_key_arn
    delete_on_termination = true
  }

  user_data = templatefile("${path.module}/user_data.sh.tftpl", {
    bucket      = var.bucket_name
    region      = var.region
    max_minutes = var.max_runtime_minutes
    run_args    = var.run_args
  })
  user_data_replace_on_change = true

  tags = merge(var.tags, { Name = var.name_prefix })

  depends_on = [aws_iam_role_policy.this]
}
