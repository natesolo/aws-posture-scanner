import pytest

from scanner.checks.iam import check_root_mfa, check_user_mfa


class FakeClientError(Exception):
    def __init__(self, code):
        self.response = {"Error": {"Code": code}}


class FakeIAM:
    """users: name -> {"console": bool or error code, "mfa": bool}. page_size forces pagination."""

    def __init__(self, users=None, root_mfa=1, page_size=100):
        self.users = users or {}
        self.root_mfa = root_mfa
        self.page_size = page_size

    def get_account_summary(self):
        return {"SummaryMap": {"AccountMFAEnabled": self.root_mfa}}

    def list_users(self, Marker=None):
        names = list(self.users)
        start = int(Marker or 0)
        page = names[start:start + self.page_size]
        end = start + len(page)
        resp = {"Users": [{"UserName": n} for n in page], "IsTruncated": end < len(names)}
        if resp["IsTruncated"]:
            resp["Marker"] = str(end)
        return resp

    def get_login_profile(self, UserName):
        console = self.users[UserName]["console"]
        if isinstance(console, str):
            raise FakeClientError(console)
        if not console:
            raise FakeClientError("NoSuchEntity")
        return {"LoginProfile": {"UserName": UserName}}

    def list_mfa_devices(self, UserName):
        return {"MFADevices": [{"SerialNumber": "x"}] if self.users[UserName]["mfa"] else []}


def test_root_with_mfa_passes():
    assert check_root_mfa(FakeIAM(root_mfa=1)) == []


def test_root_without_mfa_is_critical():
    [finding] = check_root_mfa(FakeIAM(root_mfa=0))
    assert finding.severity == "CRITICAL"


def test_console_user_without_mfa_is_flagged():
    [finding] = check_user_mfa(FakeIAM({"alice": {"console": True, "mfa": False}}))
    assert finding.resource == "alice"
    assert finding.severity == "HIGH"


def test_console_user_with_mfa_passes():
    assert check_user_mfa(FakeIAM({"bob": {"console": True, "mfa": True}})) == []


def test_user_without_console_is_skipped():
    assert check_user_mfa(FakeIAM({"ci-bot": {"console": False, "mfa": False}})) == []


def test_pagination_reaches_every_user():
    users = {f"u{i}": {"console": True, "mfa": False} for i in range(5)}
    findings = check_user_mfa(FakeIAM(users, page_size=2))
    assert sorted(f.resource for f in findings) == sorted(users)


def test_unexpected_error_is_raised_not_hidden():
    with pytest.raises(FakeClientError):
        check_user_mfa(FakeIAM({"x": {"console": "AccessDenied", "mfa": False}}))


# --- access key age ---------------------------------------------------------

from datetime import datetime, timedelta, timezone  # noqa: E402

from scanner.checks.iam import check_access_key_age  # noqa: E402

NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)


class FakeIAMKeys(FakeIAM):
    """keys: name -> list of (age_days, status)."""

    def __init__(self, keys, page_size=100):
        super().__init__({n: {"console": False, "mfa": False} for n in keys}, page_size=page_size)
        self.keys = keys

    def list_access_keys(self, UserName):
        return {"AccessKeyMetadata": [
            {"AccessKeyId": f"AKIAEXAMPLE{i:04d}", "Status": status, "CreateDate": NOW - timedelta(days=age)}
            for i, (age, status) in enumerate(self.keys[UserName])
        ]}


def test_new_key_passes():
    assert check_access_key_age(FakeIAMKeys({"dev": [(30, "Active")]}), now=NOW) == []


def test_old_active_key_is_flagged_without_full_key_id():
    [finding] = check_access_key_age(FakeIAMKeys({"dev": [(200, "Active")]}), now=NOW)
    assert finding.severity == "MEDIUM"
    assert finding.resource == "dev/0000"
    assert "200 days" in finding.detail
    assert "AKIA" not in finding.resource + finding.detail


def test_old_inactive_key_is_ignored():
    assert check_access_key_age(FakeIAMKeys({"dev": [(400, "Inactive")]}), now=NOW) == []


def test_exactly_90_days_passes():
    assert check_access_key_age(FakeIAMKeys({"dev": [(90, "Active")]}), now=NOW) == []
