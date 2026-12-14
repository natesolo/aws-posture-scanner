# The role the scanner's code runs as. Read-only, and only the calls the checks make.
data "aws_iam_policy_document" "ecs_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "task" {
  name               = "${local.name}-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

data "aws_iam_policy_document" "scan" {
  statement {
    sid = "S3PublicAccessCheck"
    actions = [
      "s3:ListAllMyBuckets",
      "s3:GetBucketPublicAccessBlock",
    ]
    resources = ["*"]
  }

  statement {
    sid = "IamChecks"
    actions = [
      "iam:GetAccountSummary",
      "iam:ListUsers",
      "iam:GetLoginProfile",
      "iam:ListMFADevices",
      "iam:ListAccessKeys",
    ]
    resources = ["*"]
  }

  statement {
    sid       = "SecurityGroupCheck"
    actions   = ["ec2:DescribeSecurityGroups"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "scan" {
  name   = "read-only-posture-checks"
  role   = aws_iam_role.task.id
  policy = data.aws_iam_policy_document.scan.json
}

output "task_role_arn" {
  value = aws_iam_role.task.arn
}
