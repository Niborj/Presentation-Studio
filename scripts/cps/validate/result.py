from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Check:
    id: str
    status: str            # pass | warn | fail | info
    message: str
    details: list = field(default_factory=list)
    slide: int | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def summarize(checks: list[Check]) -> dict:
    s = {"pass": 0, "warn": 0, "fail": 0, "info": 0}
    for c in checks:
        s[c.status] = s.get(c.status, 0) + 1
    return s
