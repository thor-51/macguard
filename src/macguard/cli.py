from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from pathlib import Path
from typing import List, Optional

from . import __version__
from .checks.base import all_checks
from .models import Status
from .report import html_out, json_out, terminal
from .runner import run_checks
from .system import System


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="macguard",
        description="A read-only, plain-English security checkup for your Mac.",
    )
    p.add_argument("--json", action="store_true", help="print machine-readable JSON")
    p.add_argument(
        "--explain",
        action="store_true",
        help="show the exact commands each check ran",
    )
    p.add_argument(
        "--online",
        action="store_true",
        help="also run checks that make macOS contact Apple (e.g. pending updates)",
    )
    p.add_argument(
        "--html",
        nargs="?",
        const="macguard-report.html",
        metavar="FILE",
        help="also save an easy-to-read report (default: macguard-report.html)",
    )
    p.add_argument(
        "--open",
        action="store_true",
        help="save the HTML report and open it in your browser",
    )
    p.add_argument("--list", action="store_true", help="list available checks and exit")
    p.add_argument("--version", action="version", version=f"macguard {__version__}")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.list:
        for check in all_checks():
            tag = " (online)" if check.online else ""
            print(f"{check.id:<16} [{check.severity.label}] {check.title}{tag}")
        return 0

    if sys.platform != "darwin" and not os.environ.get("MACGUARD_ALLOW_ANY_OS"):
        print("macguard currently supports macOS only.", file=sys.stderr)
        return 2

    system = System()
    results = run_checks(system, online=args.online)

    if args.json:
        print(json_out.render(results, __version__))
    else:
        color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
        print(terminal.render(results, __version__, explain=args.explain, color=color), end="")

    html_path = args.html or ("macguard-report.html" if args.open else None)
    if html_path:
        target = Path(html_path)
        generated = system.now().strftime("%d %b %Y, %H:%M")
        try:
            target.write_text(html_out.render(results, __version__, generated), encoding="utf-8")
        except OSError as exc:
            print(f"Could not save the report: {exc}", file=sys.stderr)
            return 2
        print(f"\nReport saved to {target.resolve()}", file=sys.stderr if args.json else sys.stdout)
        if args.open:
            webbrowser.open(target.resolve().as_uri())

    # Exit codes: 0 all fine, 1 a check failed, 2 unsupported OS or bad usage,
    # 3 nothing could be checked at all (every check errored).
    attempted = [r for r in results if r.status is not Status.SKIPPED]
    if attempted and all(r.status is Status.ERROR for r in attempted):
        print(
            "macguard could not check anything. Is this a supported macOS version? "
            "Run 'macguard --explain' for details.",
            file=sys.stderr,
        )
        return 3
    return 1 if any(r.status is Status.FAIL for r in results) else 0
