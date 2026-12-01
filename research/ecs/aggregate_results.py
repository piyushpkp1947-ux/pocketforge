"""Aggregate live ECS JSON results without hiding resource outcomes."""

from __future__ import annotations

import json
from pathlib import Path


def classify(result: dict) -> str:
    if result.get("passed"):
        return "verified_pass"
    actions = result.get("actions", [])
    if "resource_gate_block" in actions:
        return "resource_deferred"
    if "model_error" in actions or "model_error_fallback" in actions:
        return "model_error"
    if not actions:
        return "missing_or_interrupted"
    return "verified_fail_or_incomplete"


def aggregate(paths: list[Path]) -> dict:
    rows = []
    for path in paths:
        if not path.exists():
            rows.append({"file": str(path), "status": "missing_or_interrupted"})
            continue
        result = json.loads(path.read_text(encoding="utf-8"))
        rows.append({
            "file": str(path),
            "task": result.get("task"),
            "status": classify(result),
            "durationSeconds": result.get("durationSeconds"),
            "contextUsed": result.get("contextUsed"),
            "actions": result.get("actions", []),
        })
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return {"rows": rows, "counts": counts}


if __name__ == "__main__":
    paths = [Path(arg) for arg in __import__("sys").argv[1:]]
    report = aggregate(paths)
    out = Path("research/results/multitask_aggregate.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
