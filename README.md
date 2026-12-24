# aws-posture-scanner

[![ci](https://github.com/natesolo/aws-posture-scanner/actions/workflows/ci.yml/badge.svg)](https://github.com/natesolo/aws-posture-scanner/actions/workflows/ci.yml)

Scans an AWS account every morning for risky settings, saves a report to S3, and alerts Slack when it finds something. Runs as a scheduled ECS Fargate task, deployed by Terraform through GitHub Actions with OIDC.

![Slack alert for an open SSH security group](docs/slack-alert.png)

## Architecture

```mermaid
flowchart LR
    GH[GitHub Actions] -- OIDC --> ECR[ECR<br/>scanned image]
    GH -- terraform apply --> ECS
    SCH[EventBridge Scheduler<br/>daily 7 AM] --> ECS[ECS Fargate task]
    ECR --> ECS
    ECS -- read-only API calls --> AWS[S3 / IAM / EC2]
    ECS --> S3[S3<br/>JSON report]
    ECS -- only if findings --> SL[Slack]
```

## Checks

| Check | Severity | Flags |
|---|---|---|
| `s3_public_access_block` | HIGH | Bucket with Block Public Access missing or partly off |
| `iam_root_mfa` | CRITICAL | Root user without MFA |
| `iam_user_mfa` | HIGH | IAM user with a console password and no MFA |
| `iam_access_key_age` | MEDIUM | Active access key older than 90 days (shows last 4 characters only) |
| `ec2_open_security_group` | HIGH | SSH, RDP, or all traffic open to `0.0.0.0/0` or `::/0` |

## Security design

- **Least privilege.** The task role allows only the 8 read-only API calls the checks make, plus `s3:PutObject` on the report prefix. It can't read, list, or delete reports.
- **Split roles.** The execution role pulls the image, writes logs, and reads the Slack webhook from SSM. The scanner's code never sees SSM.
- **Locked-down task.** Non-root user, read-only root filesystem, no inbound traffic, outbound HTTPS only. No NAT gateway.
- **Scheduler can't escalate.** It can run only this task family and pass only the scanner's two roles.
- **Report bucket.** Private, encrypted, HTTPS-only, reports deleted after 90 days.
- **Fails loudly.** Unexpected AWS errors (like `AccessDenied`) crash the scan instead of producing a false "all clear."

## CI/CD

| Event | AWS role | Steps |
|---|---|---|
| Pull request | `github-posture-scanner-plan` (read-only) | Tests, image build, non-root check, `terraform plan` |
| Push to `main` | `github-posture-scanner-deploy` | Tests, build and push (immutable commit tag), vulnerability gate, `terraform apply` |

- **No stored AWS keys.** GitHub gets 1-hour credentials through OIDC. The trust policy matches the repo's owner and repo IDs.
- **Deploy role can't change itself.** OIDC and CI roles live in a separate `bootstrap/` stack applied once by hand. The deploy role can only manage roles named `aws-posture-scanner-*`.
- **Vulnerability gate.** Any CRITICAL finding in the ECR scan blocks the deploy, unless that exact CVE is in [`.github/scan-exceptions.txt`](.github/scan-exceptions.txt) with a reason and an expiry date.

## Accepted risk

- **Image vulnerabilities.** Adding `apt-get upgrade` to the build cut scan findings from 16 HIGH to 5. The rest have no Debian fix yet.
- **2 CRITICAL CVEs in perl** are accepted until 2027-01-16. Perl is part of the Debian base image, but the scanner is Python and never runs it. Next step: a distroless base image.

## Run it

```bash
# Tests (no AWS needed)
pip install -r requirements-dev.txt && pytest -q

# Local scan against your account
python -m scanner.main
```

**First-time setup:** apply `bootstrap/` with admin credentials, store a Slack webhook with `scripts/set-webhook.sh`, then push to `main`. CI handles every deploy after that.

## Cost

A few cents a month: one Fargate run of a few seconds a day, a small ECR repo, and S3 reports. No load balancer or NAT gateway.

## Limitations

- Security groups are checked in one region (us-east-1) only.
- Single account. No AWS Organizations support.
- The CI deploy role uses `PowerUserAccess` for non-IAM services. Next step: a scoped policy.
