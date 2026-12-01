"""Bounded verifier-led repair with output and syntax gates.

The repair loop is deliberately small: a failed candidate is shown to the
model together with the verifier log, then at most ``max_attempts`` repairs
are requested.  Every response is extracted and compiled before pytest is
run, so prose or malformed patches cannot be mistaken for a repair.
"""

from __future__ import annotations

import argparse
import ast
import json
import shutil
import subprocess
import tempfile
import re
from pathlib import Path

from integrated_runner import call_ollama_http, extract_source, memory_headroom
from recovery import RecoveryController, Admission


def summarize_verifier_log(log: str, limit: int = 1800) -> str:
    """Extract compact, actionable constraints from pytest output."""
    lines = [line.strip() for line in log.splitlines() if line.strip()]
    selected = []
    for line in lines:
        if ("FAILED " in line or "AssertionError" in line or
                line.startswith("E       ") or "ImportError" in line or
                "SyntaxError" in line):
            selected.append(line)
    if not selected:
        selected = lines[-12:]
    summary = "\n".join(selected)
    return summary[:limit]


def summarize_test_contract(test_text: str, limit: int = 900) -> str:
    """Turn simple equality assertions into plain-language repair constraints."""
    contracts = []
    for line in test_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("assert ") or "==" not in stripped:
            continue
        expression, expected = stripped[7:].split("==", 1)
        contracts.append(f"Required behavior: {expression.strip()} must return {expected.strip()}")
    return "\n".join(contracts)[:limit]


def failure_signature(log: str) -> str:
    """Return a stable signature for repeated verifier failures."""
    lines = []
    for line in log.splitlines():
        stripped = line.strip()
        if stripped.startswith("FAILED "):
            # Ignore changing actual values; retain the failing test identity.
            lines.append(stripped.split(" - ", 1)[0])
        elif stripped.startswith("ERROR collecting "):
            lines.append(stripped)
    return "\n".join(lines)


def classify_failure(log: str) -> str:
    """Classify the verifier failure to select a repair strategy."""
    lowered = log.lower()
    if ("syntaxerror" in lowered or "importerror" in lowered
            or "error collecting" in lowered or "test_contamination" in lowered):
        return "format_or_interface"
    if "failed " in lowered or "assertionerror" in lowered:
        return "semantic_behavior"
    if not log.strip():
        return "no_verifier_output"
    return "unknown"


def verify(task_dir: Path, source_name: str, candidate: str) -> tuple[bool, str]:
    test_file = next(task_dir.glob("test_*.py"))
    with tempfile.TemporaryDirectory(prefix="pocketforge-repair-") as tmp:
        path = Path(tmp)
        (path / source_name).write_text(candidate, encoding="utf-8")
        shutil.copy2(test_file, path / test_file.name)
        completed = subprocess.run(
            ["python", "-m", "pytest", "-q"], cwd=path,
            capture_output=True, text=True, check=False,
        )
        return completed.returncode == 0, (completed.stdout + completed.stderr)[-4000:]


def has_test_contamination(candidate: str) -> bool:
    """Reject pytest-style tests copied into the production module."""
    try:
        tree = ast.parse(candidate)
    except SyntaxError:
        return False
    if any(isinstance(node, ast.Assert) for node in tree.body):
        return True
    return any(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
        for node in ast.walk(tree)
    )


def select_source_file(task_dir: Path, test_file: Path) -> Path:
    """Select the module imported by the test, ignoring decoy candidates."""
    test_text = test_file.read_text(encoding="utf-8")
    imported = re.findall(r"(?:from|import)\s+([A-Za-z_]\w*)", test_text)
    for module in imported:
        candidate = task_dir / f"{module}.py"
        if candidate.exists() and not candidate.name.startswith("test_"):
            return candidate
    candidates = [
        p for p in task_dir.glob("*.py")
        if not p.name.startswith("test_") and "candidate" not in p.name
    ]
    if len(candidates) == 1:
        return candidates[0]
    raise ValueError("could not identify the production source imported by the test")


def repair(task_dir: Path, initial_result: Path, output: Path, context_tokens: int = 512,
           max_attempts: int = 2, model: str = "qwen3:1.7b",
           min_headroom_bytes: int | None = None,
           recovery_state: Path | None = None) -> dict:
    if max_attempts < 0:
        raise ValueError("max_attempts must be non-negative")
    result = json.loads(initial_result.read_text(encoding="utf-8"))
    tests = next(task_dir.glob("test_*.py"))
    source_file = select_source_file(task_dir, tests)
    candidate = extract_source(result.get("rawOutput", ""), source_file.name)
    before_pass, before_log = verify(task_dir, source_file.name, candidate)
    raw = ""
    error = ""
    code = None
    attempts = []
    stagnation_detected = False
    resource_deferred = False
    recovery = (RecoveryController.load(recovery_state)
                if recovery_state and recovery_state.exists()
                else RecoveryController())
    after_pass = before_pass
    after_log = before_log
    previous_signature = failure_signature(after_log)
    failure_class = classify_failure(after_log)
    for attempt in range(1, max_attempts + 1):
        if after_pass:
            break
        if min_headroom_bytes is not None:
            available = memory_headroom()
            admission = recovery.admit(
                available["availablePhysicalBytes"], available["availablePagefileBytes"]
            )
            effective_floor_block = admission is not Admission.ALLOW
            if (available["availablePhysicalBytes"] < min_headroom_bytes or
                    available["availablePagefileBytes"] < min_headroom_bytes or
                    effective_floor_block):
                resource_deferred = True
                attempts.append({
                    "attempt": attempt,
                    "modelReturnCode": None,
                    "rawOutputLength": 0,
                    "error": "repair admission deferred: insufficient headroom",
                    "passed": False,
                    "resourceDeferred": True,
                    "headroom": available,
                    "admission": admission.value,
                })
                break
        failure_constraints = summarize_verifier_log(after_log)
        strategy = ("repair the module interface and output formatting first"
                    if failure_class == "format_or_interface"
                    else "repair the behavior to satisfy every failing assertion")
        contamination_rule = (
            "The previous candidate contained test functions. Do not include any "
            "function whose name starts with test_, pytest imports, assertions, "
            "or test code; return only the requested production module.\n"
            if "test_contamination" in after_log else ""
        )
        compact_evidence = failure_constraints or "The candidate did not satisfy the verifier."
        behavioral_contract = summarize_test_contract(tests.read_text(encoding="utf-8"))
        prompt = (
            f"Repair this Python implementation. Return ONLY complete {source_file.name} contents, "
            "with no prose, filenames, imports, or markdown fences.\n"
            f"{contamination_rule}"
            f"Current implementation:\n{candidate}\n\n"
            f"Behavioral contract (do not copy as code):\n{behavioral_contract}\n"
            f"Repair strategy: {strategy}.\n"
            f"Verifier constraints (use these, but never copy test code):\n{compact_evidence}\n"
            "Return corrected production source only."
        )
        raw, error, code = call_ollama_http(model, prompt,
                                            timeout_seconds=90,
                                            context_tokens=context_tokens,
                                            keep_alive="0s")
        attempt_record = {"attempt": attempt, "modelReturnCode": code,
                          "rawOutputLength": len(raw), "error": error}
        if code == 0 and raw.strip():
            candidate = extract_source(raw, source_file.name)
            try:
                compile(candidate, source_file.name, "exec")
            except SyntaxError as exc:
                after_log = f"syntax_error: {exc}"
                attempt_record["validationError"] = "syntax_error"
                attempt_record["passed"] = False
                failure_class = classify_failure(after_log)
            else:
                if has_test_contamination(candidate):
                    after_log = "test_contamination: production source contains a test_ function"
                    attempt_record["validationError"] = "test_contamination"
                    attempt_record["passed"] = False
                    failure_class = classify_failure(after_log)
                else:
                    after_pass, after_log = verify(task_dir, source_file.name, candidate)
                    attempt_record["passed"] = after_pass
                    failure_class = classify_failure(after_log)
                    current_signature = failure_signature(after_log)
                    if not after_pass and current_signature and current_signature == previous_signature:
                        stagnation_detected = True
                        attempt_record["stagnation"] = True
                    previous_signature = current_signature
        else:
            after_log = error
            attempt_record["passed"] = False
        if code == 0:
            recovery.observe(allocation_failed=False)
        elif code is not None:
            available = memory_headroom()
            recovery.observe(
                allocation_failed=True,
                available_physical_bytes=available["availablePhysicalBytes"],
                available_pagefile_bytes=available["availablePagefileBytes"],
            )
        attempts.append(attempt_record)
    record = {
        "task": task_dir.name,
        "model": model,
        "contextTokens": context_tokens,
        "beforePass": before_pass,
        "afterPass": after_pass,
        "modelReturnCode": code,
        "headroomBefore": memory_headroom(),
        "beforeLog": before_log,
        "afterLog": after_log,
        "rawRepairOutput": raw,
        "maxAttempts": max_attempts,
        "attempts": attempts,
        "stagnationDetected": stagnation_detected,
        "failureClass": failure_class,
        "minHeadroomBytes": min_headroom_bytes,
        "resourceDeferred": resource_deferred,
        "recovery": {
            "failures": recovery.failures,
            "cooldownRemaining": recovery.cooldown_remaining,
            "learnedPhysicalFloorBytes": recovery.learned_physical_floor_bytes,
            "learnedPagefileFloorBytes": recovery.learned_pagefile_floor_bytes,
        },
    }
    if recovery_state:
        recovery_state.parent.mkdir(parents=True, exist_ok=True)
        recovery.save(recovery_state)
        record["recoveryStatePath"] = str(recovery_state)
    output.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("task_dir", type=Path)
    parser.add_argument("initial_result", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--context-tokens", type=int, default=512)
    parser.add_argument("--max-attempts", type=int, default=2)
    parser.add_argument("--model", default="qwen3:1.7b")
    parser.add_argument("--min-headroom-bytes", type=int, default=2_000_000_000)
    parser.add_argument("--recovery-state", type=Path, default=None)
    args = parser.parse_args()
    print(json.dumps(repair(args.task_dir, args.initial_result, args.output,
                            args.context_tokens, args.max_attempts, args.model,
                            args.min_headroom_bytes, args.recovery_state), indent=2))
