from __future__ import annotations

from dataclasses import dataclass
from typing import List, Type

from ..models import CheckResult, Severity, Status


@dataclass
class Outcome:
    """What a check's evaluate() returns. Keep it small and plain."""

    status: Status
    summary: str
    evidence: str = ""


class Check:
    """Base class. To add a check, subclass this and decorate with @register."""

    id: str = ""
    title: str = ""
    severity: Severity = Severity.MEDIUM
    why: str = ""  # one plain-English sentence: why this matters
    fix: str = ""  # exact steps a non-technical person can follow
    online: bool = False  # True if the check makes the OS contact the internet

    def evaluate(self, system) -> Outcome:  # pragma: no cover - interface
        raise NotImplementedError

    def result(self, outcome: Outcome) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            title=self.title,
            severity=self.severity,
            status=outcome.status,
            summary=outcome.summary,
            why=self.why,
            fix=self.fix,
            evidence=outcome.evidence,
        )

    def run(self, system) -> CheckResult:
        return self.result(self.evaluate(system))


ISSUES_URL = "https://github.com/thor-51/macguard/issues"


def unexpected(what: str, evidence: str = "") -> Outcome:
    """Outcome for output we could not understand (often a macOS version we haven't seen)."""
    return Outcome(
        Status.WARN,
        f"macOS gave an answer macguard doesn't understand, so it can't tell. Please report it "
        f"at {ISSUES_URL} and include the output of 'macguard --explain' ({what}).",
        evidence,
    )


_REGISTRY: List[Type[Check]] = []


def register(cls: Type[Check]) -> Type[Check]:
    _REGISTRY.append(cls)
    return cls


def all_checks() -> List[Check]:
    from . import load_all  # noqa: F401  (importing registers every check)

    load_all()
    return [cls() for cls in _REGISTRY]
