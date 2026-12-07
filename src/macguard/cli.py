from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from . import __version__
from .checks.base import all_checks
from .models import Status
from .report import json_out, terminal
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

    results = run_checks(System(), online=args.online)

    if args.json:
        print(json_out.render(results, __version__))
    else:
        color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
        print(terminal.render(results, __version__, explain=args.explain, color=color), end="")

    # Exit 1 if any check failed, so scripts and CI can react.
    return 1 if any(r.status is Status.FAIL for r in results) else 0
