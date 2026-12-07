import re

from ..models import Severity, Status
from .base import Check, Outcome, register

_DELAY = re.compile(r"delay is (\d+) second")
_WARN_AFTER = 300  # more than 5 minutes: warn
_FAIL_AFTER = 3600  # more than 1 hour: fail


def human_duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} seconds"
    if seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''}"
    hours = seconds / 3600
    return f"{hours:g} hour{'s' if hours != 1 else ''}"


@register
class ScreenLock(Check):
    id = "screenlock"
    title = "Screen lock"
    severity = Severity.MEDIUM
    why = "If you step away, anyone nearby can use your Mac until the lock kicks in."
    fix = (
        "Open System Settings > Lock Screen, then set 'Require password after screen saver "
        "begins or display is turned off' to 'Immediately' or a short time."
    )

    def evaluate(self, system) -> Outcome:
        # sysadminctl prints its answer on stderr, so read both streams.
        r = system.run(["sysadminctl", "-screenLock", "status"])
        if r.error:
            return Outcome(Status.ERROR, f"Could not check screen lock ({r.error}).")
        text = (r.stdout + "\n" + r.stderr).strip()
        low = text.lower()

        m = _DELAY.search(low)
        if m:
            seconds = int(m.group(1))
            wait = human_duration(seconds)
            if seconds > _FAIL_AFTER:
                msg = f"Your Mac waits {wait} before asking for a password."
                return Outcome(Status.FAIL, msg, text)
            if seconds > _WARN_AFTER:
                msg = f"Your Mac waits {wait} before asking for a password. Shorter is safer."
                return Outcome(Status.WARN, msg, text)
            return Outcome(Status.PASS, f"A password is required after {wait}.", text)
        if "immediate" in low:
            return Outcome(Status.PASS, "A password is required immediately.", text)
        if "off" in low:
            return Outcome(Status.FAIL, "Your Mac does not ask for a password after sleep.", text)
        return Outcome(Status.WARN, "Unexpected screen lock output.", text)
