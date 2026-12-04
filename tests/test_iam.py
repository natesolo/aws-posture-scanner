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
