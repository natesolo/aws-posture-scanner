import json

import boto3

from scanner.checks.iam import check_root_mfa, check_user_mfa
from scanner.checks.s3 import check_public_access_block


def run():
    s3 = boto3.client("s3")
    iam = boto3.client("iam")
    findings = [
        *check_public_access_block(s3),
        *check_root_mfa(iam),
        *check_user_mfa(iam),
    ]
    print(json.dumps([f.to_dict() for f in findings], indent=2))
    return findings


if __name__ == "__main__":
    run()
