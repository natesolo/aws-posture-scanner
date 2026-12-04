from scanner.models import Finding

CHECK = "ec2_open_security_group"
ADMIN_PORTS = {22: "SSH", 3389: "RDP"}
ANYWHERE = {"0.0.0.0/0", "::/0"}


def _groups(ec2):
    token = None
    while True:
        resp = ec2.describe_security_groups(**({"NextToken": token} if token else {}))
        yield from resp.get("SecurityGroups", [])
        token = resp.get("NextToken")
        if not token:
            return


def _open_to_anywhere(rule):
    v4 = {r.get("CidrIp") for r in rule.get("IpRanges", [])}
    v6 = {r.get("CidrIpv6") for r in rule.get("Ipv6Ranges", [])}
    return bool((v4 | v6) & ANYWHERE)


def _exposed(rule):
    """What the rule exposes to the internet, or None if it's not a risk we flag."""
    if rule.get("IpProtocol") == "-1":
        return "all traffic"
    start, end = rule.get("FromPort"), rule.get("ToPort")
    if start is None or end is None:
        return None
    hits = [name for port, name in ADMIN_PORTS.items() if start <= port <= end]
    return ", ".join(hits) or None


def check_open_security_groups(ec2):
    """Flag security groups that let the whole internet reach SSH, RDP, or every port."""
    findings = []
    for group in _groups(ec2):
        for rule in group.get("IpPermissions", []):
            if not _open_to_anywhere(rule):
                continue
            exposed = _exposed(rule)
            if exposed:
                findings.append(Finding(
                    CHECK, group["GroupId"], "HIGH",
                    f"{exposed} open to the internet ({group.get('GroupName', '')})",
                ))
    return findings
