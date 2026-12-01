"""Summarize live records for the resource-boundary finding."""

from __future__ import annotations

import json
from pathlib import Path


def summarize(paths: list[Path]) -> list[dict]:
    rows = []
    for path in paths:
        if not path.exists():
            continue
        item = json.loads(path.read_text(encoding="utf-8"))
        headroom = item.get("memoryHeadroom", {})
        rows.append({
            "file": str(path),
            "task": item.get("task"),
            "model": item.get("model"),
            "context": item.get("contextUsed", item.get("contextTokens")),
            "passed": item.get("passed"),
            "durationSeconds": item.get("durationSeconds"),
            "physicalBeforeCall": headroom.get("availablePhysicalBytes"),
            "pagefileBeforeCall": headroom.get("availablePagefileBytes"),
            "actions": item.get("actions", []),
        })
    return rows


if __name__ == "__main__":
    paths = [Path(arg) for arg in __import__("sys").argv[1:]]
    rows = summarize(paths)
    out = Path("research/results/resource_boundary_summary.json")
    out.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(json.dumps(rows, indent=2))
