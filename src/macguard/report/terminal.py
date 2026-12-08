from __future__ import annotations

from typing import List

from ..models import CheckResult, Status

_ICON = {
    Status.PASS: "✔",
    Status.FAIL: "✘",
    Status.WARN: "!",
    Status.ERROR: "?",
    Status.SKIPPED: "-",
}
_COLOR = {
    Status.PASS: "32",
    Status.FAIL: "31",
    Status.WARN: "33",
    Status.ERROR: "35",
    Status.SKIPPED: "90",
}
# Problems first, most severe first; passes last.
_ORDER = {
    Status.FAIL: 0,
    Status.WARN: 1,
    Status.ERROR: 2,
    Status.SKIPPED: 3,
    Status.PASS: 4,
}


def _paint(text: str, status: Status, color: bool) -> str:
    return f"\033[{_COLOR[status]}m{text}\033[0m" if color else text


def render(
    results: List[CheckResult], version: str, explain: bool = False, color: bool = False
) -> str:
    ordered = sorted(results, key=lambda r: (_ORDER[r.status], -int(r.severity)))
    passed = sum(r.status is Status.PASS for r in results)
    fails = sum(r.status is Status.FAIL for r in results)

    lines = [f"macguard {version} - macOS security checkup", ""]
    skipped = sum(r.status is Status.SKIPPED for r in results)
    note = f" {skipped} skipped." if skipped else ""
    lines.append(f"{passed} of {len(results)} checks passed.{note}")
    if fails:
        lines.append(f"{fails} {'issue needs' if fails == 1 else 'issues need'} your attention.")
    lines.append("")

    problems = [r for r in ordered if r.status in (Status.FAIL, Status.WARN)]
    if len(problems) >= 2:
        lines.append("Start with these:")
        for i, r in enumerate(problems[:3], 1):
            lines.append(f"  {i}. {r.title}")
        lines.append("")

    for r in ordered:
        icon = _paint(_ICON[r.status], r.status, color)
        if r.status in (Status.PASS, Status.SKIPPED):
            lines.append(f"{icon} {r.title}: {r.summary}")
        else:
            lines.append(f"{icon} {r.title} [{r.severity.label}]")
            for part in r.summary.splitlines():
                lines.append(f"    {part}")
            if r.why:
                lines.append(f"    Why it matters: {r.why}")
            if r.fix and r.status in (Status.FAIL, Status.WARN):
                lines.append(f"    How to fix: {r.fix}")
        if explain:
            for cmd in r.commands:
                lines.append(f"    ran: {cmd}")
        if r.status not in (Status.PASS, Status.SKIPPED):
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"
