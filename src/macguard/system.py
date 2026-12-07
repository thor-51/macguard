"""The ONLY module that talks to the operating system.

Keeping all command execution and local I/O here makes every check easy to test
with fake output and makes it easy to audit exactly what macguard does on your
machine. Everything it does is recorded in `log` and shown by `--explain`.
"""

from __future__ import annotations

import socket
import subprocess
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Sequence


@dataclass
class CommandResult:
    returncode: int
    stdout: str = ""
    stderr: str = ""
    error: Optional[str] = None  # set when the command could not run at all

    @property
    def ok(self) -> bool:
        return self.error is None and self.returncode == 0


class System:
    """Runs read-only commands and records them (for --explain)."""

    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout
        self.log: List[str] = []

    def run(self, cmd: Sequence[str], timeout: Optional[float] = None) -> CommandResult:
        self.log.append(" ".join(cmd))
        try:
            proc = subprocess.run(
                list(cmd),
                capture_output=True,
                text=True,
                timeout=timeout or self.timeout,
                check=False,
            )
        except FileNotFoundError:
            return CommandResult(127, error="command not found")
        except subprocess.TimeoutExpired:
            return CommandResult(124, error="command timed out")
        except OSError as exc:  # e.g. permission denied
            return CommandResult(126, error=str(exc))
        return CommandResult(proc.returncode, proc.stdout, proc.stderr)

    def port_open(self, port: int, host: str = "127.0.0.1", timeout: float = 1.0) -> bool:
        """True if something on this machine is listening on the port."""
        self.log.append(f"connect {host}:{port}")
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            return False

    def now(self) -> datetime:
        return datetime.now()
