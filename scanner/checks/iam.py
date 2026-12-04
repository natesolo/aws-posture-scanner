from scanner.checks.aws_errors import error_code
from scanner.models import Finding

ROOT_CHECK = "iam_root_mfa"
USER_CHECK = "iam_user_mfa"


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
