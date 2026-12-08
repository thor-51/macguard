from datetime import datetime
from fnmatch import fnmatch

import pytest

from macguard.system import CommandResult


class FakeSystem:
    """Stands in for macguard.system.System, returning canned output."""

    def __init__(self, responses=None, open_ports=(), now=None, files=None):
        self.responses = responses or {}
        self.files = files or {}
        self.open_ports = set(open_ports)
        self._now = now or datetime(2026, 12, 8, 12, 0, 0)
        self.log = []

    def run(self, cmd, timeout=None):
        key = " ".join(cmd)
        self.log.append(key)
        return self.responses.get(key, CommandResult(127, error="command not found"))

    def port_open(self, port, host="127.0.0.1", timeout=1.0):
        self.log.append(f"connect {host}:{port}")
        return port in self.open_ports

    def glob(self, pattern):
        self.log.append(f"scan {pattern}")
        return sorted(p for p in self.files if fnmatch(p, pattern))

    def read_json(self, path):
        return self.files.get(path)

    def now(self):
        return self._now


@pytest.fixture
def fake():
    return FakeSystem


def ok(stdout="", stderr=""):
    return CommandResult(0, stdout, stderr)
