from ..models import Severity, Status
from .base import Check, Outcome, register


@register
class Gatekeeper(Check):
    id = "gatekeeper"
    title = "App safety checks (Gatekeeper)"
    severity = Severity.HIGH
    why = "Gatekeeper stops apps from unknown developers from opening without your approval."
    fix = (
        "Open System Settings > Privacy & Security > 'Allow applications from' and choose "
        "'App Store' or 'App Store and identified developers'."
    )

    def evaluate(self, system) -> Outcome:
        r = system.run(["spctl", "--status"])
        if r.error:
            return Outcome(Status.ERROR, f"Could not check Gatekeeper ({r.error}).")
        text = (r.stdout + " " + r.stderr).strip()
        low = text.lower()
        if "assessments enabled" in low:
            return Outcome(Status.PASS, "Gatekeeper is on.", text)
        if "assessments disabled" in low:
            return Outcome(Status.FAIL, "Gatekeeper is off, so any app can open.", text)
        return Outcome(Status.WARN, "Unexpected Gatekeeper output.", text)
