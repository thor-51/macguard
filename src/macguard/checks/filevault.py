from ..models import Severity, Status
from .base import Check, Outcome, register


@register
class FileVault(Check):
    id = "filevault"
    title = "Disk encryption (FileVault)"
    severity = Severity.HIGH
    why = "If your Mac is lost or stolen, encryption keeps your files unreadable to others."
    fix = "Open System Settings > Privacy & Security > FileVault, then turn it on."

    def evaluate(self, system) -> Outcome:
        r = system.run(["fdesetup", "status"])
        if r.error:
            return Outcome(Status.ERROR, f"Could not check FileVault ({r.error}).")
        text = r.stdout.strip()
        low = text.lower()
        if "filevault is on" in low:
            return Outcome(Status.PASS, "FileVault is on.", text)
        if "filevault is off" in low:
            return Outcome(Status.FAIL, "FileVault is off, so your disk is not encrypted.", text)
        return Outcome(Status.WARN, "Unexpected FileVault output.", text or r.stderr.strip())
