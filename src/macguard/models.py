from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any, Dict, List


class Status(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    WARN = "warn"
    SKIPPED = "skipped"  # could not be checked (e.g. needs admin rights)
    ERROR = "error"  # the check itself broke or output was unreadable


class Severity(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3

    @property
    def label(self) -> str:
        return self.name.lower()


@dataclass
class CheckResult:
    check_id: str
    title: str
    severity: Severity
    status: Status
    summary: str
    why: str = ""
    fix: str = ""
    evidence: str = ""
    commands: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.check_id,
            "title": self.title,
            "severity": self.severity.label,
            "status": self.status.value,
            "summary": self.summary,
            "why": self.why,
            "fix": self.fix,
            "evidence": self.evidence,
            "commands": self.commands,
        }
