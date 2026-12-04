import json

import boto3

from scanner.checks.ec2 import check_open_security_groups
from scanner.checks.iam import check_access_key_age, check_root_mfa, check_user_mfa
from scanner.checks.s3 import check_public_access_block


def run():
    s3 = boto3.client("s3")
    iam = boto3.client("iam")
    ec2 = boto3.client("ec2")
    findings = [
        *check_public_access_block(s3),
        *check_root_mfa(iam),
        *check_user_mfa(iam),
        *check_access_key_age(iam),
        *check_open_security_groups(ec2),
    ]
    print(json.dumps([f.to_dict() for f in findings], indent=2))
    return findings


if __name__ == "__main__":
    run()
