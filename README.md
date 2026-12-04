# aws-posture-scanner

Scheduled ECS Fargate task that scans an AWS account for risky config (public S3, no MFA, old keys, open SGs) and reports to S3 + Slack. Built with Terraform and GitHub Actions (OIDC).

Status: in progress.
