from datetime import datetime

from conftest import FakeSystem, ok

from macguard.checks.backups import Backups
from macguard.checks.remote_access import RemoteAccess
from macguard.checks.screenlock import ScreenLock, human_duration
from macguard.checks.updates import AutoUpdates, PendingUpdates
from macguard.models import Status
from macguard.system import CommandResult

DOMAIN = "/Library/Preferences/com.apple.SoftwareUpdate"
AUTO = f"defaults read {DOMAIN} AutomaticallyInstallMacOSUpdates"
CRIT = f"defaults read {DOMAIN} CriticalUpdateInstall"
MISSING = CommandResult(1, "", "The domain/default pair of (x, y) does not exist")
LOCK = "sysadminctl -screenLock status"


# ---- automatic updates ----
def test_auto_updates_on():
    res = AutoUpdates().run(FakeSystem({AUTO: ok("1\n"), CRIT: ok("1\n")}))
    assert res.status is Status.PASS


def test_auto_updates_unset_uses_default_and_passes():
    res = AutoUpdates().run(FakeSystem({AUTO: MISSING, CRIT: MISSING}))
    assert res.status is Status.PASS


def test_security_updates_off_fails():
    res = AutoUpdates().run(FakeSystem({AUTO: ok("1\n"), CRIT: ok("0\n")}))
    assert res.status is Status.FAIL


def test_macos_updates_off_warns():
    res = AutoUpdates().run(FakeSystem({AUTO: ok("0\n"), CRIT: ok("1\n")}))
    assert res.status is Status.WARN


def test_auto_updates_command_missing_is_error():
    assert AutoUpdates().run(FakeSystem({})).status is Status.ERROR


# ---- pending updates (online) ----
REAL_UPDATES = """Software Update Tool

Finding available software
Software Update found the following new or updated software:
* Label: Safari27.2TahoeAuto-27.2
Title: Safari, Version: 27.2, Size: 250130KiB, Recommended: YES,
* Label: macOS Tahoe 26.7.3-25G342
Title: macOS Tahoe 26.7.3, Version: 26.7.3, Size: 3107325KiB, Recommended: YES, Action: restart,
"""


def test_pending_updates_found():
    res = PendingUpdates().run(FakeSystem({"softwareupdate -l": ok(REAL_UPDATES)}))
    assert res.status is Status.WARN
    assert "2 updates are waiting" in res.summary
    assert "Safari 27.2" in res.summary


def test_pending_updates_does_not_repeat_the_version():
    res = PendingUpdates().run(FakeSystem({"softwareupdate -l": ok(REAL_UPDATES)}))
    assert "macOS Tahoe 26.7.3," in res.summary or res.summary.count("26.7.3") == 1


def test_pending_updates_none():
    out = ok("", "Software Update Tool\n\nFinding available software\nNo new software available.")
    res = PendingUpdates().run(FakeSystem({"softwareupdate -l": out}))
    assert res.status is Status.PASS


def test_pending_updates_timeout_is_error():
    out = CommandResult(124, error="command timed out")
    assert PendingUpdates().run(FakeSystem({"softwareupdate -l": out})).status is Status.ERROR


# ---- screen lock ----
def test_screenlock_real_output_8_hours_fails():
    stderr = "2026-12-08 04:02:05.429 sysadminctl[4686:495360] screenLock delay is 28800 seconds"
    res = ScreenLock().run(FakeSystem({LOCK: ok("", stderr)}))
    assert res.status is Status.FAIL
    assert "8 hours" in res.summary


def test_screenlock_immediate_passes():
    res = ScreenLock().run(FakeSystem({LOCK: ok("", "screenLock delay is immediate")}))
    assert res.status is Status.PASS


def test_screenlock_short_delay_passes_and_medium_warns():
    five = ScreenLock().run(FakeSystem({LOCK: ok("", "screenLock delay is 300 seconds")}))
    thirty = ScreenLock().run(FakeSystem({LOCK: ok("", "screenLock delay is 1800 seconds")}))
    assert five.status is Status.PASS
    assert thirty.status is Status.WARN


def test_screenlock_off_fails():
    res = ScreenLock().run(FakeSystem({LOCK: ok("", "screenLock is off")}))
    assert res.status is Status.FAIL


def test_human_duration():
    assert human_duration(30) == "30 seconds"
    assert human_duration(60) == "1 minute"
    assert human_duration(900) == "15 minutes"
    assert human_duration(28800) == "8 hours"


# ---- remote access ----
def test_remote_access_all_closed():
    assert RemoteAccess().run(FakeSystem()).status is Status.PASS


def test_remote_access_open_port_warns():
    res = RemoteAccess().run(FakeSystem(open_ports={22}))
    assert res.status is Status.WARN
    assert "Remote Login" in res.summary


# ---- backups ----
DEST = "tmutil destinationinfo"
LATEST = "tmutil latestbackup"


def test_backups_not_set_up_warns():
    fake = FakeSystem({DEST: CommandResult(1, "", "tmutil: No destinations configured.")})
    assert Backups().run(fake).status is Status.WARN


def test_backups_recent_passes():
    path = "/Volumes/Backup/Backups.backupdb/Mac/2026-12-06-101010"
    fake = FakeSystem({DEST: ok("Name : Backup"), LATEST: ok(path)})
    assert Backups().run(fake).status is Status.PASS


def test_backups_old_warns():
    path = "/Volumes/Backup/Backups.backupdb/Mac/2026-11-01-101010"
    fake = FakeSystem(
        {DEST: ok("Name : Backup"), LATEST: ok(path)}, now=datetime(2026, 12, 8, 12, 0, 0)
    )
    res = Backups().run(fake)
    assert res.status is Status.WARN
    assert "37 days ago" in res.summary


def test_backups_disk_not_connected_warns():
    fake = FakeSystem(
        {
            DEST: ok("Name : Backup"),
            LATEST: CommandResult(1, "", "Failed to mount backup destination, error: ..."),
        }
    )
    res = Backups().run(fake)
    assert res.status is Status.WARN
    assert "not connected" in res.summary
