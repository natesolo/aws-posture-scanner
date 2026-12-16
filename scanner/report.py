"""Turns findings into a JSON report for S3 and a short Slack alert. No AWS calls except via the clients passed in."""

import json
import urllib.request
from collections import Counter
from datetime import datetime, timezone

SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
MAX_SLACK_LINES = 10


def build_report(findings, now=None):
    now = now or datetime.now(timezone.utc)
    counts = Counter(f.severity for f in findings)
    return {
        "scanned_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total": len(findings),
        "by_severity": {s: counts[s] for s in SEVERITY_ORDER if counts[s]},
        "findings": [f.to_dict() for f in findings],
    }


def report_key(report):
    """reports/2026/12/16/scan-130000Z.json — sorted by date when listed."""
    ts = datetime.strptime(report["scanned_at"], "%Y-%m-%dT%H:%M:%SZ")
    return ts.strftime("reports/%Y/%m/%d/scan-%H%M%SZ.json")


def save_report(s3, bucket, report):
    key = report_key(report)
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(report, indent=2).encode(),
        ContentType="application/json",
    )
    return key


def slack_escape(text):
    """Resource names come from the account being scanned. Don't let one ping @channel."""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def format_slack(report, key):
    counts = ", ".join(f"{n} {s}" for s, n in report["by_severity"].items())
    ordered = sorted(report["findings"], key=lambda f: SEVERITY_ORDER.index(f["severity"]))
    lines = [f"*AWS posture scan: {report['total']} finding(s)* ({counts})"]
    lines += [
        f"• *{f['severity']}* `{slack_escape(f['check'])}` {slack_escape(f['resource'])}: {slack_escape(f['detail'])}"
        for f in ordered[:MAX_SLACK_LINES]
    ]
    if len(ordered) > MAX_SLACK_LINES:
        lines.append(f"…and {len(ordered) - MAX_SLACK_LINES} more")
    lines.append(f"Full report: `s3://…/{key}`")
    return "\n".join(lines)


def post_to_slack(webhook_url, text):
    req = urllib.request.Request(
        webhook_url,
        data=json.dumps({"text": text}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status
