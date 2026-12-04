from scanner.checks.ec2 import check_open_security_groups


def rule(proto="tcp", start=22, end=22, v4=(), v6=()):
    return {
        "IpProtocol": proto, "FromPort": start, "ToPort": end,
        "IpRanges": [{"CidrIp": c} for c in v4],
        "Ipv6Ranges": [{"CidrIpv6": c} for c in v6],
    }


class FakeEC2:
    """pages: list of lists of security groups, to exercise NextToken pagination."""

    def __init__(self, *pages):
        self.pages = pages

    def describe_security_groups(self, NextToken=None):
        i = int(NextToken or 0)
        resp = {"SecurityGroups": self.pages[i]}
        if i + 1 < len(self.pages):
            resp["NextToken"] = str(i + 1)
        return resp


def sg(gid, *rules):
    return {"GroupId": gid, "GroupName": gid, "IpPermissions": list(rules)}


def test_ssh_open_to_world_is_high():
    [f] = check_open_security_groups(FakeEC2([sg("sg-1", rule(v4=["0.0.0.0/0"]))]))
    assert f.severity == "HIGH" and "SSH" in f.detail


def test_ipv6_anywhere_counts():
    [f] = check_open_security_groups(FakeEC2([sg("sg-1", rule(start=3389, end=3389, v6=["::/0"]))]))
    assert "RDP" in f.detail


def test_all_traffic_open_is_flagged():
    [f] = check_open_security_groups(FakeEC2([sg("sg-1", rule(proto="-1", start=None, end=None, v4=["0.0.0.0/0"]))]))
    assert "all traffic" in f.detail


def test_port_range_covering_ssh_is_flagged():
    [f] = check_open_security_groups(FakeEC2([sg("sg-1", rule(start=0, end=1024, v4=["0.0.0.0/0"]))]))
    assert "SSH" in f.detail


def test_ssh_from_office_ip_passes():
    assert check_open_security_groups(FakeEC2([sg("sg-1", rule(v4=["203.0.113.10/32"]))])) == []


def test_https_open_to_world_passes():
    assert check_open_security_groups(FakeEC2([sg("sg-1", rule(start=443, end=443, v4=["0.0.0.0/0"]))])) == []


def test_pagination_reaches_every_group():
    open_ssh = rule(v4=["0.0.0.0/0"])
    findings = check_open_security_groups(FakeEC2([sg("sg-1", open_ssh)], [sg("sg-2", open_ssh)]))
    assert [f.resource for f in findings] == ["sg-1", "sg-2"]
