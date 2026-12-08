import importlib

_MODULES = (
    "autologin",
    "backups",
    "extensions",
    "filevault",
    "firewall",
    "gatekeeper",
    "remote_access",
    "screenlock",
    "sip",
    "updates",
)


def load_all() -> None:
    """Import every check module so each registers itself."""
    for name in _MODULES:
        importlib.import_module(f"{__name__}.{name}")
