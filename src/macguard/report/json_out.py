from __future__ import annotations

import json
from typing import List

from ..models import CheckResult, Status


def render(results: List[CheckResult], version: str) -> str:
    summary = {s.value: sum(r.status is s for r in results) for s in Status}
    summary["total"] = len(results)
    payload = {
        "version": version,
        "summary": summary,
        "results": [r.to_dict() for r in results],
    }
    return json.dumps(payload, indent=2)
