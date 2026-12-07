from ..models import Severity, Status
from .base import Check, Outcome, register

# Services that let other computers connect to this Mac, by their usual port.
_SERVICES = {
    22: "Remote Login (SSH)",
    5900: "Screen Sharing / Remote Management",
    445: "File Sharing (SMB)",
}


@register
class RemoteAccess(Check):
    id = "remote-access"
    title = "Remote access and sharing"
    severity = Severity.MEDIUM
    why = "Every enabled sharing service is another way in if a password is weak or leaked."
    fix = (
        "Open System Settings > General > Sharing and turn off Remote Login, Screen Sharing, "
        "and File Sharing unless you use them."
    )

    def evaluate(self, system) -> Outcome:
        open_services = [
            f"{name} (port {port})" for port, name in _SERVICES.items() if system.port_open(port)
        ]
        if open_services:
            listing = ", ".join(open_services)
            msg = f"Something is accepting connections: {listing}. Fine if you turned it on."
            return Outcome(Status.WARN, msg, listing)
        return Outcome(Status.PASS, "No remote login, screen sharing, or file sharing is on.")
