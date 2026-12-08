"""Self-contained HTML report: one file, no scripts, no network, works offline.

Every piece of text is escaped, because some of it (like extension names) comes from
files on disk that we do not control.
"""

from __future__ import annotations

import html
from typing import List

from ..models import CheckResult, Status

_CSS = """
:root{--bg:#f6f7f9;--card:#fff;--text:#1d2330;--muted:#5d6678;--line:#e3e6ec;
--bad:#c62828;--warn:#b26a00;--ok:#1b7f3b;--info:#6b7280;--chip:#eef0f4}
@media (prefers-color-scheme:dark){:root{--bg:#10131a;--card:#181c25;--text:#e9ecf2;
--muted:#9aa3b5;--line:#2a3040;--bad:#ff6b6b;--warn:#ffb454;--ok:#4cc77a;--info:#9aa3b5;
--chip:#222838}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);
font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
main{max-width:760px;margin:0 auto;padding:28px 18px 60px}
h1{font-size:1.5rem;margin:0}.sub{color:var(--muted);margin:2px 0 22px}
h2{font-size:1.1rem;margin:32px 0 10px}
.summary{background:var(--card);border:1px solid var(--line);border-radius:14px;
padding:20px 22px;display:flex;gap:22px;align-items:center;flex-wrap:wrap}
.big{font-size:2.6rem;font-weight:700;line-height:1}.big small{font-size:1rem;
font-weight:500;color:var(--muted)}
.msg{font-size:1.05rem}.start{margin:14px 0 0;padding-left:1.2rem}
.card{background:var(--card);border:1px solid var(--line);border-left:5px solid var(--info);
border-radius:12px;padding:16px 18px;margin:12px 0}
.card.fail{border-left-color:var(--bad)}.card.warn{border-left-color:var(--warn)}
.card.error,.card.skipped{border-left-color:var(--info)}
.head{display:flex;justify-content:space-between;gap:10px;align-items:baseline;
flex-wrap:wrap}.head h3{margin:0;font-size:1.05rem}
.chip{font-size:.75rem;background:var(--chip);color:var(--muted);border-radius:99px;
padding:2px 10px}
.card p{margin:8px 0}.label{font-weight:600}.card ul{margin:6px 0;padding-left:1.2rem}
.ok-list{list-style:none;padding:0;margin:0;background:var(--card);
border:1px solid var(--line);border-radius:12px}
.ok-list li{padding:10px 16px;border-top:1px solid var(--line)}
.ok-list li:first-child{border-top:0}.ok-list b{color:var(--ok)}
.muted{color:var(--muted)}
details{margin-top:8px;color:var(--muted);font-size:.9rem}
pre{white-space:pre-wrap;word-break:break-word;background:var(--chip);border-radius:8px;
padding:10px;font-size:.82rem;color:var(--text)}
footer{margin-top:34px;color:var(--muted);font-size:.85rem}
"""

_CHIP = {
    Status.FAIL: "Needs attention",
    Status.WARN: "Worth a look",
    Status.ERROR: "Couldn't check",
    Status.SKIPPED: "Not checked",
}


def _e(text: str) -> str:
    return html.escape(text, quote=True)


def _rich(text: str) -> str:
    """Escape text; first line is a paragraph, '- ' lines become a bullet list."""
    out: List[str] = []
    bullets: List[str] = []

    def flush() -> None:
        if bullets:
            out.append("<ul>" + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>")
            bullets.clear()

    for line in text.splitlines():
        if line.startswith("- "):
            bullets.append(_e(line[2:]))
        elif line.strip():
            flush()
            out.append(f"<p>{_e(line)}</p>")
    flush()
    return "".join(out)


def _card(r: CheckResult) -> str:
    parts = [
        f'<section class="card {r.status.value}">',
        f'<div class="head"><h3>{_e(r.title)}</h3>'
        f'<span class="chip">{_e(_CHIP[r.status])} · {_e(r.severity.label)} priority</span></div>',
        _rich(r.summary),
    ]
    if r.why and r.status in (Status.FAIL, Status.WARN, Status.ERROR):
        parts.append(f'<p><span class="label">Why it matters:</span> {_e(r.why)}</p>')
    if r.fix and r.status in (Status.FAIL, Status.WARN):
        parts.append(f'<p><span class="label">How to fix it:</span> {_e(r.fix)}</p>')
    detail = "\n".join(filter(None, [r.evidence] + [f"ran: {c}" for c in r.commands]))
    if detail:
        parts.append(
            f"<details><summary>What macguard looked at</summary><pre>{_e(detail)}</pre></details>"
        )
    parts.append("</section>")
    return "".join(parts)


def render(results: List[CheckResult], version: str, generated: str = "") -> str:
    order = {Status.FAIL: 0, Status.WARN: 1}
    problems = sorted(
        (r for r in results if r.status in order),
        key=lambda r: (order[r.status], -int(r.severity)),
    )
    passed = [r for r in results if r.status is Status.PASS]
    errors = [r for r in results if r.status is Status.ERROR]
    skipped = [r for r in results if r.status is Status.SKIPPED]

    if not problems:
        message = "Nothing needs fixing right now."
    elif len(problems) == 1:
        message = "1 thing needs your attention."
    else:
        message = f"{len(problems)} things need your attention."

    body = [
        "<h1>macguard</h1>",
        f'<p class="sub">Mac security checkup{" · " + _e(generated) if generated else ""}</p>',
        '<div class="summary"><div class="big">'
        f"{len(passed)}<small> of {len(results)} checks passed</small></div>"
        f'<div class="msg">{_e(message)}',
    ]
    if len(problems) >= 2:
        items = "".join(f"<li>{_e(r.title)}</li>" for r in problems[:3])
        body.append(f'<ol class="start">{items}</ol>')
        body.append('<div class="muted">Start with these, in this order.</div>')
    body.append("</div></div>")

    if problems:
        body.append("<h2>What to fix</h2>")
        body.extend(_card(r) for r in problems)
    if errors:
        body.append("<h2>Couldn't check</h2>")
        body.extend(_card(r) for r in errors)
    if passed:
        body.append("<h2>Looks good</h2><ul class='ok-list'>")
        body.extend(f"<li><b>✔</b> {_e(r.title)}: {_e(r.summary)}</li>" for r in passed)
        body.append("</ul>")
    if skipped:
        body.append("<h2>Not checked</h2><ul class='ok-list'>")
        body.extend(
            f"<li>{_e(r.title)}: <span class='muted'>{_e(r.summary)}</span></li>" for r in skipped
        )
        body.append("</ul>")

    body.append(
        f"<footer>macguard {_e(version)} · Made on your Mac; nothing was sent anywhere. "
        "This report can include app and account names, so look it over before sharing it."
        "</footer>"
    )
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<meta name='color-scheme' content='light dark'>"
        "<meta http-equiv='Content-Security-Policy' "
        "content=\"default-src 'none'; style-src 'unsafe-inline'\">"
        f"<title>macguard report</title><style>{_CSS}</style></head>"
        f"<body><main>{''.join(body)}</main></body></html>"
    )
