# Default VPC public subnets with a public IP: no NAT gateway, which would cost ~$32/month.
data "aws_vpc" "default" {
  default = true
}

# Fargate isn't available in use1-az3, so leave that zone out.
data "aws_availability_zones" "fargate" {
  state            = "available"
  exclude_zone_ids = ["use1-az3"]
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
  filter {
    name   = "availability-zone"
    values = data.aws_availability_zones.fargate.names
  }
}

# Nothing can connect in. The task only makes outbound HTTPS calls to AWS APIs.
resource "aws_security_group" "task" {
  name        = "${local.name}-task"
  description = "No inbound; outbound HTTPS to AWS APIs"
  vpc_id      = data.aws_vpc.default.id

  egress {
    description = "HTTPS to AWS APIs"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
