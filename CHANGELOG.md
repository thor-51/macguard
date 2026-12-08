# Changelog

## 0.1.0 (unreleased)
- Core engine: check registry, runner with error isolation, mockable system layer.
- Checks: FileVault, firewall, Gatekeeper, SIP, automatic login, automatic updates,
  waiting updates (`--online`), screen lock, remote access and sharing, Time Machine backups,
  browser extensions (Chromium-based browsers).
- Terminal and JSON reports, `--explain` and `--online` flags.
- Readable HTML report (`--html`, `--open`): one self-contained file, no scripts, works offline.
- Terminal report lists the top problems first under "Start with these".
