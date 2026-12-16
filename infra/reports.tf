data "aws_caller_identity" "current" {}

# Where every scan's JSON report is stored.
resource "aws_s3_bucket" "reports" {
  bucket = "${local.name}-reports-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_public_access_block" "reports" {
  bucket                  = aws_s3_bucket.reports.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "reports" {
  bucket = aws_s3_bucket.reports.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Reports older than 90 days are deleted, so storage stays tiny.
resource "aws_s3_bucket_lifecycle_configuration" "reports" {
  bucket = aws_s3_bucket.reports.id
  rule {
    id     = "expire-old-reports"
    status = "Enabled"
    filter {
      prefix = "reports/"
    }
    expiration {
      days = 90
    }
  }
}

# Refuse any request that isn't over HTTPS.
data "aws_iam_policy_document" "reports_tls_only" {
  statement {
    sid     = "DenyInsecureTransport"
    effect  = "Deny"
    actions = ["s3:*"]
    resources = [
      aws_s3_bucket.reports.arn,
      "${aws_s3_bucket.reports.arn}/*",
    ]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "reports" {
  bucket     = aws_s3_bucket.reports.id
  policy     = data.aws_iam_policy_document.reports_tls_only.json
  depends_on = [aws_s3_bucket_public_access_block.reports]
}

# The scanner can add reports. It can't read, list, or delete them.
data "aws_iam_policy_document" "write_reports" {
  statement {
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.reports.arn}/reports/*"]
  }
}

resource "aws_iam_role_policy" "write_reports" {
  name   = "write-scan-reports"
  role   = aws_iam_role.task.id
  policy = data.aws_iam_policy_document.write_reports.json
}

# The Slack webhook lives in SSM, created by hand (see README). ECS reads it at
# startup with the execution role and hands it to the container as an env var.
# SSM reserves names starting with "aws", so this one can't use local.name.
locals {
  webhook_param_arn = "arn:aws:ssm:us-east-1:${data.aws_caller_identity.current.account_id}:parameter/posture-scanner/slack-webhook"
}

data "aws_iam_policy_document" "read_webhook" {
  statement {
    actions   = ["ssm:GetParameters"]
    resources = [local.webhook_param_arn]
  }
}

resource "aws_iam_role_policy" "read_webhook" {
  name   = "read-slack-webhook"
  role   = aws_iam_role.execution.id
  policy = data.aws_iam_policy_document.read_webhook.json
}

output "report_bucket" {
  value = aws_s3_bucket.reports.bucket
}
