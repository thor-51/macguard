from ..models import Severity, Status
from .base import Check, Outcome, register


@register
class SystemIntegrityProtection(Check):
    id = "sip"
    title = "System protection (SIP)"
    severity = Severity.HIGH
    why = "System Integrity Protection stops malware from tampering with core macOS files."
    fix = (
        "Only Recovery Mode can turn this back on: restart into Recovery, open Terminal "
        "and run 'csrutil enable'. If you didn't turn it off yourself, treat that as suspicious."
    )

    def evaluate(self, system) -> Outcome:
        r = system.run(["csrutil", "status"])
        if r.error:
            return Outcome(Status.ERROR, f"Could not check SIP ({r.error}).")
        text = r.stdout.strip()
        low = text.lower()
        if "custom configuration" in low or "unknown" in low:
            return Outcome(Status.WARN, "SIP has a custom configuration.", text)
        if "disabled" in low:
            return Outcome(Status.FAIL, "SIP is off.", text)
        if "enabled" in low:
            return Outcome(Status.PASS, "SIP is on.", text)
        return Outcome(Status.WARN, "Unexpected SIP output.", text or r.stderr.strip())
