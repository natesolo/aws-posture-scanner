resource "aws_ecs_cluster" "scanner" {
  name = local.name
}

resource "aws_cloudwatch_log_group" "scanner" {
  name              = "/ecs/${local.name}"
  retention_in_days = 14
}

# Used by ECS itself (not your code) to pull the image and write logs.
resource "aws_iam_role" "execution" {
  name               = "${local.name}-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_ecs_task_definition" "scanner" {
  family                   = local.name
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([{
    name                   = "scanner"
    image                  = "${aws_ecr_repository.scanner.repository_url}:${var.image_tag}"
    essential              = true
    readonlyRootFilesystem = true
    environment = [
      { name = "REPORT_BUCKET", value = aws_s3_bucket.reports.bucket },
    ]
    secrets = [
      { name = "SLACK_WEBHOOK_URL", valueFrom = local.webhook_param_arn },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.scanner.name
        awslogs-region        = "us-east-1"
        awslogs-stream-prefix = "scan"
      }
    }
  }])
}

output "cluster_name" {
  value = aws_ecs_cluster.scanner.name
}

output "subnet_ids" {
  value = data.aws_subnets.default.ids
}

output "security_group_id" {
  value = aws_security_group.task.id
}
