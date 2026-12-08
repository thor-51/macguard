import re

from ..models import Severity, Status
from .base import Check, Outcome, register

_DOMAIN = "/Library/Preferences/com.apple.SoftwareUpdate"
_UPDATE = re.compile(r"Title:\s*(.+?),\s*Version:\s*([^,]+)")


def _read_flag(system, key):
    """Return (value, error). value is True/False, or None if the key is not set."""
    r = system.run(["defaults", "read", _DOMAIN, key])
    if r.error:
        return None, r.error
    if r.ok:
        value = r.stdout.strip().lower()
        if value in ("1", "true"):
            return True, None
        if value in ("0", "false"):
            return False, None
    return None, None  # not set: the macOS default applies


def _show(value) -> str:
    return "default" if value is None else str(int(value))


@register
class AutoUpdates(Check):
    id = "auto-updates"
    title = "Automatic updates"
    severity = Severity.MEDIUM
    why = "Updates fix security holes that attackers actively use. Automatic ones close them fast."
    fix = (
        "Open System Settings > General > Software Update > (i) next to Automatic Updates, "
        "then turn on 'Install macOS updates' and 'Install Security Responses and system files'."
    )

    def evaluate(self, system) -> Outcome:
        auto, err1 = _read_flag(system, "AutomaticallyInstallMacOSUpdates")
        crit, err2 = _read_flag(system, "CriticalUpdateInstall")
        if err1 and err2:
            return Outcome(Status.ERROR, f"Could not check update settings ({err1}).")
        evidence = (
            f"AutomaticallyInstallMacOSUpdates={_show(auto)}, CriticalUpdateInstall={_show(crit)}"
        )
        if crit is False:
            return Outcome(
                Status.FAIL, "Security updates are not set to install automatically.", evidence
            )
        if auto is False:
            return Outcome(
                Status.WARN, "macOS updates are not set to install automatically.", evidence
            )
        return Outcome(Status.PASS, "Automatic updates are on.", evidence)


@register
class PendingUpdates(Check):
    id = "pending-updates"
    title = "Waiting updates"
    severity = Severity.MEDIUM
    online = True  # `softwareupdate -l` contacts Apple's servers
    why = "Updates that are available but not installed leave known security holes open."
    fix = "Open System Settings > General > Software Update and install what is waiting."

    def evaluate(self, system) -> Outcome:
        r = system.run(["softwareupdate", "-l"], timeout=120)
        if r.error:
            return Outcome(Status.ERROR, f"Could not look for updates ({r.error}).")
        text = (r.stdout + "\n" + r.stderr).strip()
        found = _UPDATE.findall(text)
        if found:
            names = ", ".join(
                t.strip() if v.strip() in t else f"{t.strip()} {v.strip()}" for t, v in found[:4]
            )
            more = f" (+{len(found) - 4} more)" if len(found) > 4 else ""
            noun = "update is" if len(found) == 1 else "updates are"
            return Outcome(Status.WARN, f"{len(found)} {noun} waiting: {names}{more}.", text)
        if "no new software available" in text.lower():
            return Outcome(Status.PASS, "Your Mac is up to date.", text)
        return Outcome(Status.WARN, "Unexpected output from the update tool.", text)
