"""Browser extension review (Chromium-based browsers).

Reads ONLY each extension's manifest.json (and its language file, to show a readable
name). It never touches your history, cookies, passwords, or any browsing data.

Limits: it reports installed extensions, including ones you turned off. Safari and
Firefox store extensions differently and are not covered yet.
"""

import posixpath
import re
from typing import Dict, List, Optional, Tuple

from ..models import Severity, Status
from .base import Check, Outcome, register

_BROWSERS = (
    ("Chrome", "Google/Chrome"),
    ("Brave", "BraveSoftware/Brave-Browser"),
    ("Edge", "Microsoft Edge"),
    ("Arc", "Arc/User Data"),
    ("Chromium", "Chromium"),
    ("Vivaldi", "Vivaldi"),
)

# Google's own built-in extensions (Docs Offline, Chrome Web Store Payments).
_BUILT_IN_IDS = {
    "ghbmnnjooekpmoecnnnilnnbdlolhkhi",
    "nmmhkkegccagdldgiimedpiccmgmieda",
}

_BROAD_HOST = re.compile(r"^(\*|https?)://\*(/.*)?$")
_MAX_LISTED = 5


def _is_broad(host: str) -> bool:
    return host == "<all_urls>" or bool(_BROAD_HOST.match(host))


def _version_key(version: str) -> Tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", version))


def _resolve_name(system, manifest_path: str, manifest: dict) -> Optional[str]:
    name = str(manifest.get("name", "")).strip()
    m = re.fullmatch(r"__MSG_(.+)__", name)
    if not m:
        return name or None
    key = m.group(1).lower()
    base = posixpath.dirname(manifest_path)
    for locale in (manifest.get("default_locale"), "en", "en_US"):
        if not locale:
            continue
        messages = system.read_json(f"{base}/_locales/{locale}/messages.json")
        for k, v in (messages or {}).items():
            if k.lower() == key and isinstance(v, dict) and v.get("message"):
                return str(v["message"]).strip()
    return None


def assess(manifest: dict) -> Tuple[List[str], bool]:
    """Return (powerful-access reasons in plain English, has access to every website)."""
    perms = {p for p in manifest.get("permissions", []) if isinstance(p, str)}
    hosts = [p for p in perms if "://" in p or p == "<all_urls>"]
    hosts += [h for h in manifest.get("host_permissions", []) if isinstance(h, str)]
    for script in manifest.get("content_scripts", []):
        if isinstance(script, dict):
            hosts += [m for m in script.get("matches", []) if isinstance(m, str)]
    broad = any(_is_broad(h) for h in hosts)

    reasons = []
    if "debugger" in perms:
        reasons.append("can control and inspect your tabs (debugger)")
    if "proxy" in perms:
        reasons.append("can reroute your internet traffic (proxy)")
    if "nativeMessaging" in perms:
        reasons.append("can talk to programs on your Mac")
    if "management" in perms:
        reasons.append("can see and disable your other extensions")
    if "history" in perms:
        reasons.append("can read your browsing history")
    if "clipboardRead" in perms:
        reasons.append("can read your clipboard")
    if broad and "cookies" in perms:
        reasons.append("can read your login cookies on every site")
    return reasons, broad


@register
class BrowserExtensions(Check):
    id = "extensions"
    title = "Browser extensions"
    severity = Severity.MEDIUM
    why = (
        "Extensions can see or change what you do online, and a forgotten or hijacked one is a "
        "common way accounts get stolen. Powerful access is fine if you trust the extension."
    )
    fix = (
        "In your browser, open the extensions page (chrome://extensions in Chrome), then remove "
        "any you don't recognize or no longer use. Turned-off extensions still count here "
        "until you remove them."
    )

    def evaluate(self, system) -> Outcome:
        # (browser, extension id) -> (version key, manifest path); keep the newest version
        newest: Dict[Tuple[str, str], Tuple[Tuple[int, ...], str]] = {}
        for browser, rel in _BROWSERS:
            pattern = f"~/Library/Application Support/{rel}/*/Extensions/*/*/manifest.json"
            for path in system.glob(pattern):
                parts = path.split("/")
                ext_id, version = parts[-3], parts[-2]
                if ext_id in _BUILT_IN_IDS:
                    continue
                key = (browser, ext_id)
                vkey = _version_key(version)
                if key not in newest or vkey > newest[key][0]:
                    newest[key] = (vkey, path)

        entries = []  # (label, reasons, broad)
        for (browser, ext_id), (_, path) in sorted(newest.items()):
            manifest = system.read_json(path)
            if manifest is None:
                continue
            name = _resolve_name(system, path, manifest) or f"extension {ext_id[:8]}"
            reasons, broad = assess(manifest)
            entries.append((f"{name} ({browser})", reasons, broad))

        if not entries:
            return Outcome(
                Status.SKIPPED,
                "No Chrome, Brave, Edge, Arc, or Vivaldi extensions found "
                "(Safari and Firefox are not covered yet).",
            )

        evidence = "\n".join(
            f"{label}: {'; '.join(reasons) or 'no unusual access'}"
            f"{' [all websites]' if broad else ''}"
            for label, reasons, broad in entries
        )
        powerful = [(label, reasons) for label, reasons, _ in entries if reasons]
        if not powerful:
            return Outcome(
                Status.PASS,
                f"{len(entries)} extensions installed; none ask for unusually powerful access.",
                evidence,
            )

        lines = [f"{len(powerful)} of {len(entries)} installed extensions have powerful access:"]
        for label, reasons in powerful[:_MAX_LISTED]:
            extra = f" (+{len(reasons) - 1} more)" if len(reasons) > 1 else ""
            lines.append(f"- {label}: {reasons[0]}{extra}")
        if len(powerful) > _MAX_LISTED:
            lines.append(f"- ...and {len(powerful) - _MAX_LISTED} more (see --json)")
        return Outcome(Status.WARN, "\n".join(lines), evidence)
