import re
from datetime import datetime

from ..models import Severity, Status
from .base import Check, Outcome, register

_STAMP = re.compile(r"(\d{4})-(\d{2})-(\d{2})-(\d{6})")
_MAX_AGE_DAYS = 7


@register
class Backups(Check):
    id = "backups"
    title = "Backups (Time Machine)"
    severity = Severity.MEDIUM
    why = "Backups are your safety net against ransomware, theft, and a dead drive."
    fix = (
        "Open System Settings > General > Time Machine, add a backup disk, and keep it "
        "connected regularly. If you back up another way (iCloud or a third-party tool), "
        "you can ignore this."
    )

    def evaluate(self, system) -> Outcome:
        dest = system.run(["tmutil", "destinationinfo"])
        if dest.error:
            return Outcome(Status.ERROR, f"Could not check Time Machine ({dest.error}).")
        dest_text = (dest.stdout + "\n" + dest.stderr).strip()
        if "no destinations configured" in dest_text.lower():
            # Only a warning: many people back up with other tools.
            return Outcome(Status.WARN, "Time Machine is not set up on this Mac.", dest_text)

        latest = system.run(["tmutil", "latestbackup"])
        if latest.error:
            return Outcome(Status.ERROR, f"Could not read backup history ({latest.error}).")
        text = (latest.stdout + "\n" + latest.stderr).strip()

        m = _STAMP.search(text)
        if not m:
            if "mount" in text.lower():
                msg = "Your backup disk is not connected, so the last backup is unknown."
                return Outcome(Status.WARN, msg, text)
            return Outcome(Status.WARN, "No completed backup was found.", text)

        year, month, day, hms = m.groups()
        when = datetime(int(year), int(month), int(day), int(hms[:2]), int(hms[2:4]), int(hms[4:]))
        days = (system.now() - when).days
        if days > _MAX_AGE_DAYS:
            return Outcome(Status.WARN, f"Your last backup was {days} days ago.", text)
        return Outcome(Status.PASS, "Your last backup was recent.", text)
