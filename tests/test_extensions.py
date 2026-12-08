from conftest import FakeSystem

from macguard.checks.extensions import BrowserExtensions, assess
from macguard.models import Status
from macguard.report import terminal
from macguard.runner import run_checks

CHROME = "~/Library/Application Support/Google/Chrome/Default/Extensions"


def manifest_path(ext_id, version="1.0_0", browser=CHROME):
    return f"{browser}/{ext_id}/{version}/manifest.json"


def run(files):
    return BrowserExtensions().run(FakeSystem(files=files))


def test_no_extensions_is_skipped():
    assert run({}).status is Status.SKIPPED


def test_benign_extension_passes():
    res = run({manifest_path("a" * 32): {"name": "Speed Control", "permissions": ["storage"]}})
    assert res.status is Status.PASS
    assert "1 extensions installed" in res.summary


def test_debugger_extension_warns_with_name():
    files = {
        manifest_path("a" * 32): {"name": "html.to.design", "permissions": ["debugger", "tabs"]},
        manifest_path("b" * 32): {"name": "Calm", "permissions": ["storage"]},
    }
    res = run(files)
    assert res.status is Status.WARN
    assert "1 of 2 installed extensions" in res.summary
    assert "html.to.design (Chrome)" in res.summary
    assert "debugger" in res.summary


def test_cookies_plus_all_sites_is_flagged_but_cookies_alone_is_not():
    both = {"name": "X", "permissions": ["cookies"], "host_permissions": ["<all_urls>"]}
    only_cookies = {"name": "Y", "permissions": ["cookies"], "host_permissions": ["https://a.com/*"]}
    assert assess(both) == ([], ["can read your login cookies on every site"], True)
    assert assess(only_cookies) == ([], [], False)


def test_broad_hosts_from_mv2_permissions_and_content_scripts():
    assert assess({"permissions": ["*://*/*"]})[2] is True
    assert assess({"content_scripts": [{"matches": ["https://*/*"]}]})[2] is True
    assert assess({"permissions": ["https://*.example.com/*"]})[2] is False


def test_localized_name_is_resolved():
    mpath = manifest_path("c" * 32)
    files = {
        mpath: {"name": "__MSG_extName__", "default_locale": "en", "permissions": ["management"]},
        mpath.replace("manifest.json", "_locales/en/messages.json"): {
            "extName": {"message": "Exam Proctor"}
        },
    }
    res = run(files)
    assert "Exam Proctor (Chrome)" in res.summary


def test_unresolvable_name_falls_back_to_id():
    res = run({manifest_path("d" * 32): {"name": "__MSG_x__", "permissions": ["proxy"]}})
    assert "extension dddddddd (Chrome)" in res.summary


def test_google_built_ins_are_ignored():
    docs_offline = manifest_path("ghbmnnjooekpmoecnnnilnnbdlolhkhi")
    files = {docs_offline: {"name": "Docs", "permissions": ["management"]}}
    assert run(files).status is Status.SKIPPED


def test_only_newest_version_counts_and_duplicates_collapse():
    ext = "e" * 32
    files = {
        manifest_path(ext, "1.9_0"): {"name": "Tool", "permissions": ["proxy"]},
        manifest_path(ext, "1.10_0"): {"name": "Tool", "permissions": ["storage"]},
    }
    res = run(files)  # 1.10 is newer than 1.9, and it is harmless
    assert res.status is Status.PASS
    assert "1 extensions installed" in res.summary


def test_unreadable_manifest_is_ignored():
    files = {
        manifest_path("f" * 32): None,
        manifest_path("g" * 32): {"name": "Fine", "permissions": []},
    }
    assert run(files).status is Status.PASS


def test_terminal_indents_multiline_summary():
    files = {manifest_path("a" * 32): {"name": "Dbg", "permissions": ["debugger"]}}
    text = terminal.render(run_checks(FakeSystem(files=files), [BrowserExtensions()]), "0")
    assert "\n    - Dbg (Chrome): can control and inspect your tabs (debugger)" in text


def test_common_notable_access_does_not_warn_but_is_kept_in_details():
    password_manager = {
        "name": "Vault",
        "permissions": ["nativeMessaging", "clipboardRead", "history", "cookies"],
        "host_permissions": ["<all_urls>"],
    }
    res = run({manifest_path("h" * 32): password_manager})
    assert res.status is Status.PASS
    assert "talk to programs" in res.evidence and "[all websites]" in res.evidence


def test_only_debugger_proxy_and_management_warn():
    for perm in ("debugger", "proxy", "management"):
        res = run({manifest_path("i" * 32): {"name": "T", "permissions": [perm]}})
        assert res.status is Status.WARN, perm
