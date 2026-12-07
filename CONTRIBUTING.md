# Contributing

1. Fork and clone, then: `python -m venv .venv && source .venv/bin/activate`
2. `pip install -e ".[dev]"`
3. `pytest` and `ruff check .` must pass.

New checks are very welcome. See [docs/writing-a-check.md](docs/writing-a-check.md).
Ground rules: checks must be **read-only**, need **no sudo**, and explain the
problem in plain English.
