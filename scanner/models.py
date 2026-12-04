from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Finding:
    check: str        # e.g. "s3_public_access_block"
    resource: str     # bucket name, user name, SG id
    severity: str     # CRITICAL / HIGH / MEDIUM / LOW
    detail: str       # one line a human can act on

    def to_dict(self):
        return asdict(self)
