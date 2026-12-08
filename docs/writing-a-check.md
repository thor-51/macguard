# Writing a check

A check is one small class in `src/macguard/checks/`:

```python
from ..models import Severity, Status
from .base import Check, Outcome, register


@register
class Example(Check):
    id = "example"
    title = "Something about your Mac"
    severity = Severity.MEDIUM
    why = "One plain-English sentence on why this matters."
    fix = "Exact System Settings steps a non-technical person can follow."

    def evaluate(self, system) -> Outcome:
        r = system.run(["some", "command"])      # always go through `system`
        if r.error:
            return Outcome(Status.ERROR, f"Could not check ({r.error}).")
        if "good" in r.stdout:
            return Outcome(Status.PASS, "Looks good.", r.stdout.strip())
        return Outcome(Status.FAIL, "Something is wrong.", r.stdout.strip())
```

Then:

1. Add the module to `load_all()` in `checks/__init__.py`.
2. Add test cases for pass, fail, and "command missing" in `tests/test_checks.py`.
3. Run it on a real Mac with `macguard --explain` to confirm the real output matches.

Useful extras on the `system` object: `system.run(cmd, timeout=...)` for slow commands,
`system.port_open(port)` to see if a local service is listening, and `system.now()` for
time-based checks, and `system.glob(pattern)` / `system.read_json(path)` to read small files. If your check makes macOS contact the internet, set `online = True`
on the class so it only runs with `--online`.

Rules: read-only, no sudo, never run user-supplied strings, and use the `system`
object so tests can fake the command output.
