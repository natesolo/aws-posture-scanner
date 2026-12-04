# aws-posture-scanner

[![tests](https://github.com/natesolo/aws-posture-scanner/actions/workflows/test.yml/badge.svg)](https://github.com/natesolo/aws-posture-scanner/actions/workflows/test.yml)

Scheduled ECS Fargate task that scans an AWS account for risky config (public S3, no MFA, old keys, open SGs) and reports to S3 + Slack. Built with Terraform and GitHub Actions (OIDC).

Status: in progress.
