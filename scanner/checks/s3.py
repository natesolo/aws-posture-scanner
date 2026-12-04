from scanner.checks.aws_errors import error_code
from scanner.models import Finding

CHECK = "s3_public_access_block"
FLAGS = ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")


def check_public_access_block(s3):
    """Flag buckets with Block Public Access missing or partly disabled."""
    findings = []
    for bucket in s3.list_buckets().get("Buckets", []):
        name = bucket["Name"]
        try:
            config = s3.get_public_access_block(Bucket=name)["PublicAccessBlockConfiguration"]
        except Exception as exc:
            if error_code(exc) != "NoSuchPublicAccessBlockConfiguration":
                raise
            findings.append(Finding(CHECK, name, "HIGH", "No Block Public Access config"))
            continue

        off = [flag for flag in FLAGS if not config.get(flag, False)]
        if off:
            findings.append(Finding(CHECK, name, "HIGH", "Disabled: " + ", ".join(off)))
    return findings
