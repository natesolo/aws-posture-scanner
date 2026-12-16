import json
import os

import boto3

from scanner.checks.ec2 import check_open_security_groups
from scanner.checks.iam import check_access_key_age, check_root_mfa, check_user_mfa
from scanner.checks.s3 import check_public_access_block
from scanner.report import build_report, format_slack, post_to_slack, save_report


def scan():
    s3 = boto3.client("s3")
    iam = boto3.client("iam")
    ec2 = boto3.client("ec2")
    return [
        *check_public_access_block(s3),
        *check_root_mfa(iam),
        *check_user_mfa(iam),
        *check_access_key_age(iam),
        *check_open_security_groups(ec2),
    ]


def run():
    findings = scan()
    report = build_report(findings)
    print(json.dumps(report, indent=2))

    # Both are optional so the scanner still runs on a laptop with neither set.
    bucket = os.environ.get("REPORT_BUCKET")
    webhook = os.environ.get("SLACK_WEBHOOK_URL")

    key = save_report(boto3.client("s3"), bucket, report) if bucket else "(not saved)"
    if bucket:
        print(f"Saved report to s3://{bucket}/{key}")

    # Only alert when there's something to act on. A daily "all clear" trains people to ignore the channel.
    if webhook and findings:
        post_to_slack(webhook, format_slack(report, key))
        print("Posted Slack alert")
    return findings


if __name__ == "__main__":
    run()
