import pytest
from conftest import FakeSystem, ok

from macguard.checks.autologin import AutoLogin
from macguard.checks.filevault import FileVault
from macguard.checks.firewall import Firewall
from macguard.checks.gatekeeper import Gatekeeper
from macguard.checks.sip import SystemIntegrityProtection
from macguard.models import Status
from macguard.system import CommandResult

FW = "/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate"
AL = "defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser"

CASES = [
    # (check class, command key, fake result, expected status)
    (FileVault, "fdesetup status", ok("FileVault is On."), Status.PASS),
    (FileVault, "fdesetup status", ok("FileVault is Off."), Status.FAIL),
    (FileVault, "fdesetup status", ok("???"), Status.WARN),
    (Firewall, FW, ok("Firewall is enabled. (State = 1)"), Status.PASS),
    (Firewall, FW, ok("Firewall is disabled. (State = 0)"), Status.FAIL),
    (Gatekeeper, "spctl --status", ok("assessments enabled"), Status.PASS),
    (Gatekeeper, "spctl --status", ok("assessments disabled"), Status.FAIL),
    (
        SystemIntegrityProtection,
        "csrutil status",
        ok("System Integrity Protection status: enabled."),
        Status.PASS,
    ),
    (
        SystemIntegrityProtection,
        "csrutil status",
        ok("System Integrity Protection status: disabled."),
        Status.FAIL,
    ),
    (
        SystemIntegrityProtection,
        "csrutil status",
        ok("System Integrity Protection status: unknown (Custom Configuration)."),
        Status.WARN,
    ),
    (AutoLogin, AL, ok("alice\n"), Status.FAIL),
    (
        AutoLogin,
        AL,
        CommandResult(1, "", "The domain/default pair of (x, autoLoginUser) does not exist"),
        Status.PASS,
    ),
]


@pytest.mark.parametrize("check_cls,key,result,expected", CASES)
def test_check_outcomes(check_cls, key, result, expected):
    res = check_cls().run(FakeSystem({key: result}))
    assert res.status is expected
    assert res.title and res.severity


@pytest.mark.parametrize(
    "check_cls", [FileVault, Firewall, Gatekeeper, SystemIntegrityProtection, AutoLogin]
)
def test_missing_command_is_error_not_crash(check_cls):
    res = check_cls().run(FakeSystem({}))  # every command "not found"
    assert res.status is Status.ERROR


def test_unexpected_output_tells_user_how_to_report():
    res = FileVault().run(FakeSystem({"fdesetup status": ok("???")}))
    assert res.status is Status.WARN
    assert "github.com/thor-51/macguard/issues" in res.summary
    assert "macguard --explain" in res.summary
