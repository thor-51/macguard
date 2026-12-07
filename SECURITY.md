# Security policy

macguard is read-only: it never changes settings and sends no telemetry. By default it
makes no network connections. With `--online`, macOS's own `softwareupdate` tool contacts
Apple to look for updates. Everything macguard does on your machine lives in
`src/macguard/system.py` and is shown by `macguard --explain`.

## Reporting a vulnerability

Please report security problems **privately** using GitHub's "Report a vulnerability"
button on the Security tab of this repository, not in a public issue.
