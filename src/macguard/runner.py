from __future__ import annotations

from typing import List, Optional

from .checks.base import Check, Outcome, all_checks
from .models import CheckResult, Status


def run_checks(
    system, checks: Optional[List[Check]] = None, online: bool = False
) -> List[CheckResult]:
    """Run every check. One broken check must never crash the whole run.

    Checks marked `online` are skipped unless `online=True`, because they make
    macOS itself contact the internet.
    """
    results: List[CheckResult] = []
    for check in checks if checks is not None else all_checks():
        start = len(system.log)
        if check.online and not online:
            result = check.result(
                Outcome(Status.SKIPPED, "Skipped. Run with --online to let macOS contact Apple.")
            )
        else:
            try:
                result = check.run(system)
            except Exception as exc:  # noqa: BLE001 - isolation is the whole point
                result = check.result(Outcome(Status.ERROR, f"This check crashed: {exc}"))
        result.commands = list(system.log[start:])
        results.append(result)
    return results
