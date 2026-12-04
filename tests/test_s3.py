import pytest

from scanner.checks.s3 import check_public_access_block

ALL_ON = {f: True for f in ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")}


class FakeClientError(Exception):
    def __init__(self, code):
        self.response = {"Error": {"Code": code}}


class FakeS3:
    """Stands in for boto3's S3 client. configs: bucket -> config dict, or an error code string."""

    def __init__(self, configs):
        self.configs = configs

    def list_buckets(self):
        return {"Buckets": [{"Name": name} for name in self.configs]}

    def get_public_access_block(self, Bucket):
        value = self.configs[Bucket]
        if isinstance(value, str):
            raise FakeClientError(value)
        return {"PublicAccessBlockConfiguration": value}


def test_fully_blocked_bucket_passes():
    assert check_public_access_block(FakeS3({"good": ALL_ON})) == []


def test_missing_config_is_high():
    [finding] = check_public_access_block(FakeS3({"bad": "NoSuchPublicAccessBlockConfiguration"}))
    assert finding.resource == "bad"
    assert finding.severity == "HIGH"


def test_partial_config_lists_disabled_flags():
    config = {**ALL_ON, "BlockPublicPolicy": False}
    [finding] = check_public_access_block(FakeS3({"leaky": config}))
    assert "BlockPublicPolicy" in finding.detail


def test_unexpected_error_is_raised_not_hidden():
    with pytest.raises(FakeClientError):
        check_public_access_block(FakeS3({"x": "AccessDenied"}))
