from datetime import datetime, timezone

from scanner.checks.aws_errors import error_code
from scanner.models import Finding

ROOT_CHECK = "iam_root_mfa"
USER_CHECK = "iam_user_mfa"
KEY_CHECK = "iam_access_key_age"
MAX_KEY_AGE_DAYS = 90


def check_root_mfa(iam):
    """Root isn't returned by list_users, so read MFA status from the account summary."""
    summary = iam.get_account_summary()["SummaryMap"]
    if summary.get("AccountMFAEnabled") != 1:
        return [Finding(ROOT_CHECK, "root", "CRITICAL", "Root user has no MFA")]
    return []


def _users(iam):
    marker = None
    while True:
        resp = iam.list_users(**({"Marker": marker} if marker else {}))
        yield from resp.get("Users", [])
        if not resp.get("IsTruncated"):
            return
        marker = resp["Marker"]


def _has_console_password(iam, name):
    try:
        iam.get_login_profile(UserName=name)
        return True
    except Exception as exc:
        if error_code(exc) == "NoSuchEntity":
            return False  # no console password, so console MFA doesn't apply
        raise


def check_user_mfa(iam):
    """Flag IAM users who can sign in to the console but have no MFA device."""
    findings = []
    for user in _users(iam):
        name = user["UserName"]
        if not _has_console_password(iam, name):
            continue
        if not iam.list_mfa_devices(UserName=name).get("MFADevices"):
            findings.append(Finding(USER_CHECK, name, "HIGH", "Console password but no MFA device"))
    return findings


def check_access_key_age(iam, now=None):
    """Flag active access keys older than MAX_KEY_AGE_DAYS. Keys never expire on their own."""
    now = now or datetime.now(timezone.utc)
    findings = []
    for user in _users(iam):
        name = user["UserName"]
        for key in iam.list_access_keys(UserName=name).get("AccessKeyMetadata", []):
            if key["Status"] != "Active":
                continue
            age = (now - key["CreateDate"]).days
            if age > MAX_KEY_AGE_DAYS:
                findings.append(Finding(
                    KEY_CHECK, f"{name}/{key['AccessKeyId'][-4:]}", "MEDIUM",
                    f"Active access key is {age} days old (limit {MAX_KEY_AGE_DAYS}), rotate or delete it",
                ))
    return findings
