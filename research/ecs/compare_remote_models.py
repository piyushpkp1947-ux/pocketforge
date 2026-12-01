"""Compare downloaded remote model result records without conflating safety and quality."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from policy_matrix_eval import classify_outcome


def load_records(root: Path) -> list[dict]:
    # A session directory contains several metadata files for one experiment.
    # Prefer its canonical session.json so we do not count the same run four times.
    session_files = sorted(root.rglob("session.json"))
    if session_files:
        paths = session_files
    else:
        paths = sorted(root.rglob("initial.json"))
    records = []
    for path in paths:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(value, dict):
            value["_file"] = str(path)
            records.append(value)
    return records


def compare(model_dirs: dict[str, Path]) -> dict:
    report = {}
    for model, directory in model_dirs.items():
        records = load_records(directory)
        report[model] = {
            "records": len(records),
            "outcomes": [classify_outcome(record) for record in records],
            "passed": sum(bool(record.get("passed") or record.get("afterPass")) for record in records),
            "resource_deferrals": sum(
                "resource_gate_block" in set(record.get("actions", []))
                or record.get("resourceDeferred", False)
                for record in records
            ),
            "files": [record["_file"] for record in records],
        }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--qwen3", type=Path, required=True)
    parser.add_argument("--qwen25", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = compare({"qwen3:1.7b": args.qwen3, "qwen2.5-coder:1.5b": args.qwen25})
    encoded = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
