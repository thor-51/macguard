from datetime import datetime

from conftest import FakeSystem, ok

from macguard import cli
from macguard.checks.base import Check, Outcome
from macguard.checks.filevault import FileVault
from macguard.models import Severity, Status
from macguard.report import html_out, terminal
from macguard.runner import run_checks


class Named(Check):
    def __init__(self, title, status, summary="x", severity=Severity.MEDIUM):
        self.id, self.title, self.severity = title.lower(), title, severity
        self._outcome = Outcome(status, summary)
        self.why, self.fix = "because", "do this"

    def evaluate(self, system):
        return self._outcome


def render(*checks):
    return html_out.render(run_checks(FakeSystem(), list(checks)), "0.0.0", "08 Dec 2026, 12:00")


def test_groups_and_counts():
    page = render(
        Named("A", Status.FAIL), Named("B", Status.WARN), Named("C", Status.PASS),
        Named("D", Status.SKIPPED), Named("E", Status.ERROR),
    )
    assert "What to fix" in page and "Looks good" in page
    assert "Not checked" in page and "Couldn&#x27;t check" in page
    assert "2 things need your attention." in page
    assert "<small> of 5 checks passed</small>" in page
    assert "How to fix it:" in page


def test_all_good_message():
    assert "Nothing needs fixing right now." in render(Named("A", Status.PASS))


def test_start_with_these_lists_worst_first():
    page = render(
        Named("Minor", Status.WARN, severity=Severity.LOW),
        Named("Big", Status.FAIL, severity=Severity.HIGH),
    )
    assert page.index("<li>Big</li>") < page.index("<li>Minor</li>")


def test_untrusted_text_is_escaped():
    evil = "<script>alert(1)</script>"
    page = render(Named(evil, Status.WARN, summary=f"1 of 1:\n- {evil}: bad"))
    assert evil not in page
    assert "&lt;script&gt;" in page


def test_report_has_no_scripts_or_external_loads():
    page = render(Named("A", Status.FAIL))
    assert "<script" not in page and "http://" not in page and "https://" not in page
    assert "default-src 'none'" in page


def test_bullets_become_a_list():
    page = render(Named("A", Status.WARN, summary="Header\n- one\n- two"))
    assert "<ul><li>one</li><li>two</li></ul>" in page


def test_terminal_start_with_these():
    results = run_checks(FakeSystem(), [Named("A", Status.FAIL), Named("B", Status.WARN)])
    assert "Start with these:\n  1. A\n  2. B" in terminal.render(results, "0")
    one = run_checks(FakeSystem(), [Named("A", Status.FAIL)])
    assert "Start with these" not in terminal.render(one, "0")


def test_cli_writes_html_file(tmp_path, monkeypatch, capsys):
    fake = FakeSystem({"fdesetup status": ok("FileVault is Off.")}, now=datetime(2026, 12, 8, 9, 5))
    monkeypatch.setattr(cli, "System", lambda: fake)
    monkeypatch.setattr(cli, "all_checks", lambda: [FileVault()])
    monkeypatch.setattr("macguard.runner.all_checks", lambda: [FileVault()])
    monkeypatch.setenv("MACGUARD_ALLOW_ANY_OS", "1")
    target = tmp_path / "r.html"
    code = cli.main(["--html", str(target)])
    assert code == 1  # a check failed
    page = target.read_text(encoding="utf-8")
    assert "Disk encryption" in page and "08 Dec 2026, 09:05" in page
    assert "Report saved to" in capsys.readouterr().out


def test_cli_reports_unwritable_path(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "System", lambda: FakeSystem())
    monkeypatch.setattr("macguard.runner.all_checks", lambda: [])
    monkeypatch.setenv("MACGUARD_ALLOW_ANY_OS", "1")
    assert cli.main(["--html", str(tmp_path / "missing-dir" / "r.html")]) == 2
    assert "Could not save the report" in capsys.readouterr().err
