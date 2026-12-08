import json

from conftest import FakeSystem, ok

from macguard import cli
from macguard.checks.base import Check, Outcome
from macguard.checks.filevault import FileVault
from macguard.models import Severity, Status
from macguard.report import json_out, terminal
from macguard.runner import run_checks


class Boom(Check):
    id = "boom"
    title = "Exploding check"
    severity = Severity.LOW

    def evaluate(self, system):
        raise RuntimeError("kaboom")


class Fine(Check):
    id = "fine"
    title = "Fine check"

    def evaluate(self, system):
        return Outcome(Status.PASS, "all good")


def test_crashing_check_is_isolated():
    results = run_checks(FakeSystem(), [Boom(), Fine()])
    assert [r.status for r in results] == [Status.ERROR, Status.PASS]
    assert "kaboom" in results[0].summary


def test_commands_are_recorded_per_check():
    system = FakeSystem({"fdesetup status": ok("FileVault is On.")})
    results = run_checks(system, [FileVault(), Fine()])
    assert results[0].commands == ["fdesetup status"]
    assert results[1].commands == []


def test_terminal_report_lists_problems_before_passes():
    system = FakeSystem({"fdesetup status": ok("FileVault is Off.")})
    results = run_checks(system, [Fine(), FileVault()])
    text = terminal.render(results, "0.0.0")
    assert text.index("Disk encryption") < text.index("Fine check")
    assert "How to fix:" in text
    assert "1 of 2 checks passed." in text


def test_explain_shows_commands():
    system = FakeSystem({"fdesetup status": ok("FileVault is On.")})
    text = terminal.render(run_checks(system, [FileVault()]), "0.0.0", explain=True)
    assert "ran: fdesetup status" in text


def test_json_report_shape():
    results = run_checks(FakeSystem(), [Fine()])
    data = json.loads(json_out.render(results, "9.9.9"))
    assert data["version"] == "9.9.9"
    assert data["summary"]["pass"] == 1 and data["summary"]["total"] == 1
    assert data["results"][0]["id"] == "fine"


def test_cli_list_works_on_any_os(capsys):
    assert cli.main(["--list"]) == 0
    assert "filevault" in capsys.readouterr().out


def test_cli_refuses_non_macos(monkeypatch, capsys):
    monkeypatch.setattr(cli.sys, "platform", "linux")
    monkeypatch.delenv("MACGUARD_ALLOW_ANY_OS", raising=False)
    assert cli.main([]) == 2
    assert "macOS only" in capsys.readouterr().err


class NeedsInternet(Check):
    id = "net"
    title = "Needs internet"
    online = True

    def evaluate(self, system):
        return Outcome(Status.PASS, "fetched")


def test_online_checks_skipped_by_default_and_run_with_flag():
    skipped = run_checks(FakeSystem(), [NeedsInternet()])
    assert skipped[0].status is Status.SKIPPED
    ran = run_checks(FakeSystem(), [NeedsInternet()], online=True)
    assert ran[0].status is Status.PASS


def test_skipped_checks_are_counted_in_report():
    text = terminal.render(run_checks(FakeSystem(), [NeedsInternet()]), "0.0.0")
    assert "1 skipped." in text


def test_exit_code_3_when_nothing_can_be_checked(monkeypatch, capsys):
    from macguard.checks.firewall import Firewall

    monkeypatch.setattr(cli, "System", lambda: FakeSystem())
    monkeypatch.setattr("macguard.runner.all_checks", lambda: [FileVault(), Firewall()])
    monkeypatch.setenv("MACGUARD_ALLOW_ANY_OS", "1")
    assert cli.main([]) == 3
    assert "could not check anything" in capsys.readouterr().err


def test_exit_code_0_when_some_checks_work(monkeypatch):
    system = FakeSystem({"fdesetup status": ok("FileVault is On.")})
    monkeypatch.setattr(cli, "System", lambda: system)
    monkeypatch.setattr("macguard.runner.all_checks", lambda: [FileVault(), Fine()])
    monkeypatch.setenv("MACGUARD_ALLOW_ANY_OS", "1")
    assert cli.main([]) == 0
