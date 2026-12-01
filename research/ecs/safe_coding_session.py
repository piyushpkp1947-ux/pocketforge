"""One-command safe coding session for constrained local models."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from integrated_runner import run_task
from verifier_repair import repair


def should_repair(result: dict) -> bool:
    """Repair only verifier failures, never resource deferrals or model errors."""
    actions = set(result.get("actions", []))
    if result.get("passed"):
        return False
    if {"resource_gate_block", "model_error", "model_error_fallback", "model_timeout"} & actions:
        return False
    return bool({"pytest_fail", "syntax_error"} & actions)


def run_session(task_dir: Path, output_dir: Path, *, model: str = "qwen3:1.7b",
                context_tokens: int = 512, context_ladder: list[int] | None = None,
                max_repairs: int = 2, min_headroom_bytes: int = 2_000_000_000,
                envelope_state: Path | None = None) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    recovery = output_dir / "recovery.json"
    envelope = envelope_state or (output_dir / "envelope.json")
    initial_path = output_dir / "initial.json"
    initial = run_task(
        task_dir, model, initial_path, recovery_state_path=recovery,
        context_tokens=context_tokens, context_ladder=context_ladder,
        envelope_state_path=envelope,
    )
    result = {"initial": initial, "repair": None}
    if should_repair(initial):
        repair_path = output_dir / "repair.json"
        result["repair"] = repair(
            task_dir, initial_path, repair_path, context_tokens=context_tokens,
            max_attempts=max_repairs, model=model,
            min_headroom_bytes=min_headroom_bytes, recovery_state=recovery,
        )
    result["passed"] = bool(
        (result["repair"] or result["initial"]).get("afterPass",
        (result["repair"] or result["initial"]).get("passed", False))
    )
    (output_dir / "session.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("task_dir", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--model", default="qwen3:1.7b")
    parser.add_argument("--context-tokens", type=int, default=512)
    parser.add_argument("--context-ladder", default="512")
    parser.add_argument("--max-repairs", type=int, default=2)
    parser.add_argument("--min-headroom-bytes", type=int, default=2_000_000_000)
    parser.add_argument("--envelope-state", type=Path, default=None)
    args = parser.parse_args()
    ladder = [int(value) for value in args.context_ladder.split(",")]
    print(json.dumps(run_session(
        args.task_dir, args.output_dir, model=args.model,
        context_tokens=args.context_tokens, context_ladder=ladder,
        max_repairs=args.max_repairs, min_headroom_bytes=args.min_headroom_bytes,
        envelope_state=args.envelope_state,
    ), indent=2))
