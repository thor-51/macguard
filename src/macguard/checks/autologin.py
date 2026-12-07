from ..models import Severity, Status
from .base import Check, Outcome, register


@register
class AutoLogin(Check):
    id = "autologin"
    title = "Automatic login"
    severity = Severity.MEDIUM
    why = "With automatic login, anyone who turns on your Mac gets straight into your account."
    fix = (
        "Open System Settings > Users & Groups and set 'Automatically log in as' to Off."
    )

    def evaluate(self, system) -> Outcome:
        r = system.run(
            ["defaults", "read", "/Library/Preferences/com.apple.loginwindow", "autoLoginUser"]
        )
        if r.error:
            return Outcome(Status.ERROR, f"Could not check automatic login ({r.error}).")
        if r.ok and r.stdout.strip():
            return Outcome(Status.FAIL, "Automatic login is on.", r.stdout.strip())
        if "does not exist" in r.stderr.lower():
            return Outcome(Status.PASS, "Automatic login is off.")
        return Outcome(Status.WARN, "Could not read the automatic login setting.", r.stderr.strip())
