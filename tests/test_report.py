import json
from datetime import datetime, timezone

from scanner.models import Finding
from scanner.report import build_report, format_slack, report_key, save_report

NOW = datetime(2026, 12, 16, 13, 0, 5, tzinfo=timezone.utc)
FINDINGS = [
    Finding("iam_access_key_age", "dev/1234", "MEDIUM", "Active access key is 200 days old"),
    Finding("iam_root_mfa", "root", "CRITICAL", "Root user has no MFA"),
    Finding("ec2_open_security_group", "sg-1", "HIGH", "SSH open to the internet"),
]


class FakeS3:
    def __init__(self):
        self.puts = []

    def put_object(self, **kwargs):
        self.puts.append(kwargs)


def test_report_counts_by_severity_in_order():
    report = build_report(FINDINGS, now=NOW)
    assert report["total"] == 3
    assert list(report["by_severity"]) == ["CRITICAL", "HIGH", "MEDIUM"]
    assert report["scanned_at"] == "2026-12-16T13:00:05Z"


def test_empty_scan_report():
    report = build_report([], now=NOW)
    assert report["total"] == 0 and report["by_severity"] == {} and report["findings"] == []


def test_key_is_dated_path():
    assert report_key(build_report([], now=NOW)) == "reports/2026/12/16/scan-130005Z.json"


def test_save_writes_json_to_dated_key():
    s3 = FakeS3()
    report = build_report(FINDINGS, now=NOW)
    key = save_report(s3, "my-bucket", report)
    [put] = s3.puts
    assert put["Bucket"] == "my-bucket" and put["Key"] == key
    assert json.loads(put["Body"])["total"] == 3


def test_slack_lists_critical_first():
    text = format_slack(build_report(FINDINGS, now=NOW), "k")
    lines = text.splitlines()
    assert "CRITICAL" in lines[1] and "HIGH" in lines[2] and "MEDIUM" in lines[3]


def test_slack_escapes_resource_names():
    bad = [Finding("ec2_open_security_group", "sg-<!channel>", "HIGH", "x & y")]
    text = format_slack(build_report(bad, now=NOW), "k")
    assert "<!channel>" not in text
    assert "&lt;!channel&gt;" in text and "x &amp; y" in text


def test_slack_caps_long_lists():
    many = [Finding("c", f"r{i}", "LOW", "d") for i in range(15)]
    text = format_slack(build_report(many, now=NOW), "k")
    assert "…and 5 more" in text
