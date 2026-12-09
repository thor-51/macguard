# macguard

![CI](https://github.com/thor-51/macguard/actions/workflows/ci.yml/badge.svg)

A read-only, plain-English security checkup for your Mac. 

macguard inspects your actual settings (not a questionnaire), then tells you what
is wrong, why it matters, and exactly how to fix it, with the most important
problems first.

- **Read-only:** never changes a setting.
- **Offline by default:** macguard makes no network connections and sends no telemetry. The optional `--online` flag asks macOS's own `softwareupdate` tool to contact Apple to look for waiting updates.
- **No sudo:** checks that need admin rights are skipped, not forced.
- **Transparent:** `macguard --explain` shows every command it ran.

![macguard report](docs/screenshot.png)

> Status: early development (v0.1). Not yet on PyPI or Homebrew.

## Install (from source, for now)

```bash
git clone https://github.com/thor-51/macguard.git
cd macguard
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
macguard
```

## Usage

```bash
macguard             # run the checkup
macguard --explain   # also show the exact commands each check ran
macguard --online    # also look for waiting macOS updates (contacts Apple)
macguard --json      # machine-readable output
macguard --html      # also save a readable report (macguard-report.html)
macguard --open      # save the report and open it in your browser
macguard --list      # list all checks
```

Exit codes: `0` all fine, `1` a check failed, `2` unsupported system or bad usage, `3` nothing could be checked.

## What it checks today

| Check | Why it matters |
|---|---|
| Disk encryption (FileVault) | Protects your files if the Mac is lost or stolen |
| Firewall | Blocks unwanted incoming connections |
| Gatekeeper | Stops unknown apps from opening unprompted |
| System Integrity Protection | Protects core macOS files from tampering |
| Automatic login | Prevents anyone who powers on the Mac from getting in |
| Automatic updates | Closes security holes quickly |
| Waiting updates (`--online`) | Known holes stay open until updates are installed |
| Screen lock | Limits how long an unattended Mac stays usable |
| Remote access and sharing | Fewer open doors into your Mac |
| Backups (Time Machine) | Your safety net against ransomware, theft, and disk failure |
| Browser extensions (Chrome, Brave, Edge, Arc, Vivaldi) | Flags extensions with unusually powerful access. Reads only each extension's manifest file, never your browsing data |

Planned: Safari and Firefox extensions.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and
[docs/writing-a-check.md](docs/writing-a-check.md).

## License

MIT
