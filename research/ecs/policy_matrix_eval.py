"""Aggregate controller outcomes into safety/quality decision metrics."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def classify_outcome(result: dict) -> str:
    actions = set(result.get("actions", []))
    if result.get("passed") or result.get("afterPass"):
        return "verified_success"
    if "resource_gate_block" in actions or result.get("resourceDeferred"):
        return "safe_defer"
    if "context_envelope_fallback_512" in actions:
        return "fallback_attempt"
    if result.get("stagnationDetected"):
        return "semantic_stagnation"
    if "syntax_error" in actions or result.get("failureClass") == "format_or_interface":
        return "patch_format_failure"
    if "pytest_fail" in actions or result.get("failureClass") == "semantic_behavior":
        return "semantic_failure"
    return "unclassified"


def summarize(results: list[dict]) -> dict:
    counts = Counter(classify_outcome(result) for result in results)
    total = len(results)
    return {
        "total": total,
        "counts": dict(counts),
        "safe_decision_rate": round(
            (counts["safe_defer"] + counts["fallback_attempt"] + counts["verified_success"])
            / total, 4
        ) if total else 0.0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Summarize controller JSON records")
    parser.add_argument("paths", nargs="*", type=Path,
                        help="JSON result files (directories are searched recursively)")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    candidates = []
    for path in args.paths:
        candidates.extend(path.rglob("*.json") if path.is_dir() else [path])
    records = []
    for path in sorted(set(candidates)):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(value, dict):
            records.append(value)
    report = summarize(records)
    encoded = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
