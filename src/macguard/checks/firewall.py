from ..models import Severity, Status
from .base import Check, Outcome, register

_TOOL = "/usr/libexec/ApplicationFirewall/socketfilterfw"


@register
class Firewall(Check):
    id = "firewall"
    title = "Firewall"
    severity = Severity.MEDIUM
    why = "The firewall blocks unwanted incoming connections, especially on public Wi-Fi."
    fix = "Open System Settings > Network > Firewall, then turn it on."

    def evaluate(self, system) -> Outcome:
        r = system.run([_TOOL, "--getglobalstate"])
        if r.error:
            return Outcome(Status.ERROR, f"Could not check the firewall ({r.error}).")
        text = r.stdout.strip()
        low = text.lower()
        if "disabled" in low or "state = 0" in low:
            return Outcome(Status.FAIL, "The firewall is off.", text)
        if "enabled" in low or "state = 1" in low or "state = 2" in low:
            return Outcome(Status.PASS, "The firewall is on.", text)
        return Outcome(Status.WARN, "Unexpected firewall output.", text or r.stderr.strip())
