"""Minimal end-to-end ECS runner for one development task.

The runner intentionally uses one local model call. Retrieval actions are
logged as evidence packets; deterministic validation and pytest are executed
locally. This is an integration probe, not a benchmark.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from scheduler import EvidenceCreditScheduler, SchedulerState, Credits, default_actions, ActionKind
from recovery import RecoveryController, Admission
from context_policy import ContextBudgetPolicy
from context_envelope import ContextEnvelope
from resource_cause import classify_limiting_resource


def memory_headroom() -> dict[str, int]:
    """Return physical/pagefile headroom without a third-party package.

    Windows uses GlobalMemoryStatusEx. Linux notebook runtimes use
    `/proc/meminfo`; SwapFree is treated as pagefile headroom. Other systems
    return -1 and are fail-closed by the recovery gate.
    """
    if os.name != "nt":
        try:
            values = parse_linux_meminfo(Path("/proc/meminfo").read_text(encoding="utf-8"))
            physical_kib = values.get("MemAvailable", -1)
            swap_total_kib = values.get("SwapTotal", 0)
            swap_free_kib = values.get("SwapFree", 0)
            # Many hosted Linux runtimes expose no swap. Use available RAM as
            # a conservative proxy so the runner can execute there, while the
            # resulting record remains platform-specific and non-comparable to
            # Windows pagefile measurements.
            pagefile_kib = swap_free_kib if swap_total_kib > 0 else max(physical_kib, 0)
            return {
                "availablePhysicalBytes": physical_kib * 1024,
                "availablePagefileBytes": pagefile_kib * 1024,
            }
        except (OSError, ValueError):
            return {"availablePhysicalBytes": -1, "availablePagefileBytes": -1}

    class MemoryStatus(ctypes.Structure):
        _fields_ = [
            ("length", ctypes.c_uint32),
            ("memory_load", ctypes.c_uint32),
            ("total_physical", ctypes.c_uint64),
            ("available_physical", ctypes.c_uint64),
            ("total_pagefile", ctypes.c_uint64),
            ("available_pagefile", ctypes.c_uint64),
            ("total_virtual", ctypes.c_uint64),
            ("available_virtual", ctypes.c_uint64),
            ("available_extended", ctypes.c_uint64),
        ]
    status = MemoryStatus()
    status.length = ctypes.sizeof(MemoryStatus)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return {"availablePhysicalBytes": -1, "availablePagefileBytes": -1}
    return {"availablePhysicalBytes": status.available_physical, "availablePagefileBytes": status.available_pagefile}


def parse_linux_meminfo(text: str) -> dict[str, int]:
    """Parse `/proc/meminfo` values into KiB, ignoring unknown/malformed lines."""
    values: dict[str, int] = {}
    for line in text.splitlines():
        key, separator, rest = line.partition(":")
        if not separator:
            continue
        fields = rest.strip().split()
        if not fields:
            continue
        try:
            values[key] = int(fields[0])
        except ValueError:
            continue
    return values


def call_ollama_http(model: str, prompt: str, timeout_seconds: int = 90, context_tokens: int = 4096, keep_alive: str = "30s", think: bool = False) -> tuple[str, str, int]:
    """Call the local Ollama API without CLI terminal handling."""
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "think": think,
        "keep_alive": keep_alive,
        "options": {"num_ctx": context_tokens},
    }).encode("utf-8")
    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
            return str(body.get("response", "")), "", 0
    except urllib.error.HTTPError as exc:
        return "", exc.read().decode("utf-8", errors="replace"), exc.code
    except Exception as exc:  # noqa: BLE001 - preserve the diagnostic in the result
        return "", str(exc), 1


def extract_source(raw: str, source_name: str) -> str:
    candidate = raw.strip()
    # Models sometimes render a filename as a Markdown-style heading before
    # the source. Remove that wrapper before the filename-boundary split below.
    heading = re.escape(source_name)
    candidate = re.sub(rf"^{heading}\s*\n\s*=+\s*\n", "", candidate, count=1)
    candidate = re.sub(rf"^{heading}\s*\n", "", candidate, count=1)
    # Prefer a fenced code block even when the model adds prose before it.
    fenced = re.findall(r"```(?:python)?\s*\n?(.*?)```", candidate, flags=re.S | re.I)
    if fenced:
        candidate = max(fenced, key=lambda block: ("def " in block, len(block))).strip()
    else:
        candidate = re.sub(r"^```(?:python)?\s*", "", candidate, flags=re.S)
        candidate = re.sub(r"```\s*$", "", candidate, flags=re.S)
    # Generated output sometimes appends the filename or a test import.
    stem = re.escape(Path(source_name).stem)
    candidate = re.split(rf"(?m)^\s*{re.escape(source_name)}\s*$", candidate)[0]
    candidate = re.split(rf"(?m)^(?:from\s+{stem}\s+import\s+|import\s+pytest\b)", candidate)[0]
    candidate = re.sub(rf"(?m)^\s*{re.escape(source_name)}\s*$", "", candidate)
    return candidate.strip() + "\n"


def run_task(task_dir: Path, model: str, output_path: Path, recovery_state_path: Path | None = None,
             context_tokens: int = 4096, context_ladder: list[int] | None = None,
             think: bool = False, envelope_state_path: Path | None = None) -> dict:
    source_files = [p for p in task_dir.glob("*.py") if not p.name.startswith("test_") and "candidate" not in p.name]
    test_files = list(task_dir.glob("test_*.py"))
    if len(source_files) != 1 or len(test_files) != 1:
        raise ValueError("task must have exactly one source and one test file")
    source_file, test_file = source_files[0], test_files[0]
    source = source_file.read_text(encoding="utf-8")
    tests = test_file.read_text(encoding="utf-8")
    prompt = f"""Fix this Python task. Return ONLY complete {source_file.name} contents, no markdown.\nCurrent source:\n{source}\nVisible tests:\n{tests}\nInfer the intended behavior from the tests and docstring."""

    scheduler = EvidenceCreditScheduler(SchedulerState(Credits(300_000, 2_500, 100_000)))
    actions = default_actions()
    trace = []
    raw = ""
    validation_error = None
    model_return_code = None
    model_stderr = ""
    failure_cause = None
    headroom = memory_headroom()
    recovery = RecoveryController.load(recovery_state_path) if recovery_state_path and recovery_state_path.exists() else RecoveryController()
    ladder = context_ladder or [context_tokens]
    if ladder[0] != context_tokens:
        ladder = [context_tokens, *ladder]
    ladder_index = 0
    context_policy = ContextBudgetPolicy(requested_context=context_tokens)
    estimated_fallback_context = None
    envelope = (ContextEnvelope.load(envelope_state_path)
                if envelope_state_path and envelope_state_path.exists()
                else ContextEnvelope())
    start = time.perf_counter()
    while True:
        action = scheduler.choose(actions)
        trace.append(action.action_id)
        if action.kind is ActionKind.STOP:
            break
        if action.kind is ActionKind.REASON:
            headroom = memory_headroom()
            admission = recovery.admit(headroom["availablePhysicalBytes"], headroom["availablePagefileBytes"])
            if admission is Admission.ALLOW and not envelope.admit(
                    model, ladder[ladder_index], headroom["availablePhysicalBytes"],
                    headroom["availablePagefileBytes"]):
                # A calibrated envelope can reject a known-unsafe context
                # before Ollama starts. If a lower rung exists, skip directly
                # to it; this measures proactive recovery separately from a
                # reactive native-allocation retry.
                if ladder_index + 1 < len(ladder):
                    ladder_index += 1
                    trace.append(f"context_envelope_fallback_{ladder[ladder_index]}")
                    # Keep this REASON action alive and call the model at the
                    # lower rung below; advancing the scheduler here would
                    # incorrectly jump straight to parsing an empty response.
                else:
                    admission = Admission.DEFER
            if admission is not Admission.ALLOW:
                trace.append("resource_gate_block")
                model_stderr = f"recovery admission={admission.value}"
                scheduler.observe_verifier(action, passed=False)
                break
            try:
                raw, model_stderr, model_return_code = call_ollama_http(
                    model, prompt, context_tokens=ladder[ladder_index], think=think
                )
                if model_return_code != 0 or not raw.strip():
                    failure_cause, _cause_confidence = classify_limiting_resource(
                        headroom["availablePhysicalBytes"], headroom["availablePagefileBytes"]
                    )
                    recovery.observe(
                        allocation_failed=True,
                        available_physical_bytes=headroom["availablePhysicalBytes"],
                        available_pagefile_bytes=headroom["availablePagefileBytes"],
                    )
                    envelope.observe(model, ladder[ladder_index],
                                     headroom["availablePhysicalBytes"],
                                     headroom["availablePagefileBytes"], False)
                    context_policy.learn_from_error(
                        model_stderr, context_tokens=ladder[ladder_index]
                    )
                    estimated_fallback_context = context_policy.choose_fallback(
                        headroom["availablePhysicalBytes"],
                        headroom["availablePagefileBytes"],
                    )
                    if model_return_code != 0 and ladder_index + 1 < len(ladder):
                        # A native allocation failure calibrates the learned
                        # floor, but a lower-context attempt is still allowed
                        # under the conservative static floor. This is the
                        # recovery intervention being evaluated.
                        fallback = RecoveryController()
                        fallback_admission = fallback.admit(
                            headroom["availablePhysicalBytes"],
                            headroom["availablePagefileBytes"],
                        )
                        if fallback_admission is Admission.ALLOW:
                            ladder_index += 1
                            trace.append(f"context_fallback_{ladder[ladder_index]}")
                            raw, model_stderr, model_return_code = call_ollama_http(
                                model, prompt, context_tokens=ladder[ladder_index], think=think
                            )
                            if model_return_code == 0 and raw.strip():
                                recovery.observe(allocation_failed=False)
                            else:
                                scheduler.observe_verifier(action, passed=False)
                                trace.append("model_error_fallback")
                                break
                        else:
                            scheduler.observe_verifier(action, passed=False)
                            trace.append("model_error")
                            break
                    else:
                        scheduler.observe_verifier(action, passed=False)
                        trace.append("model_error" if model_return_code != 0 else "empty_model_response")
                        break
                if model_return_code == 0 and raw.strip():
                    recovery.observe(allocation_failed=False)
                    envelope.observe(model, ladder[ladder_index],
                                     headroom["availablePhysicalBytes"],
                                     headroom["availablePagefileBytes"], True)
            except subprocess.TimeoutExpired:
                scheduler.observe_verifier(action, passed=False)
                trace.append("model_timeout")
                break
        elif action.kind is ActionKind.VALIDATE:
            candidate = extract_source(raw, source_file.name)
            try:
                compile(candidate, source_file.name, "exec")
                scheduler.observe_verifier(action, passed=True)
            except SyntaxError:
                validation_error = "syntax_error"
                scheduler.observe_verifier(action, passed=False)
                trace.append("syntax_error")
                break
        elif action.kind is ActionKind.VERIFY:
            candidate = extract_source(raw, source_file.name)
            with tempfile.TemporaryDirectory(prefix="pocketforge-ecs-") as tmp:
                tmp_path = Path(tmp)
                (tmp_path / source_file.name).write_text(candidate, encoding="utf-8")
                shutil.copy2(test_file, tmp_path / test_file.name)
                completed = subprocess.run(["python", "-m", "pytest", "-q"], cwd=tmp, capture_output=True, text=True, check=False)
                passed = completed.returncode == 0
                scheduler.observe_verifier(action, passed=passed)
                trace.append("pytest_pass" if passed else "pytest_fail")
                break
        else:
            # Retrieval actions consume credits and are represented in trace;
            # the first probe keeps retrieval deterministic and local.
            continue

    result = {
        "task": task_dir.name,
        "model": model,
        "contextTokens": context_tokens,
        "think": think,
        "contextUsed": ladder[ladder_index],
        "estimatedFallbackContext": estimated_fallback_context,
        "envelopeStatePath": str(envelope_state_path) if envelope_state_path else None,
        "actions": trace,
        "durationSeconds": round(time.perf_counter() - start, 3),
        "passed": "pytest_pass" in trace,
        "schedulerCreditsRemaining": scheduler.state.credits.__dict__,
        "verifierFailures": scheduler.state.verifier_failures,
        "verifierSuccesses": scheduler.state.verifier_successes,
        "rawOutput": raw,
        "validationError": validation_error,
        "failureCause": failure_cause,
        "modelReturnCode": model_return_code,
        "modelStderr": model_stderr,
        "memoryHeadroom": headroom,
        "recovery": {
            "failures": recovery.failures,
            "cooldownRemaining": recovery.cooldown_remaining,
            "learnedPhysicalFloorBytes": recovery.learned_physical_floor_bytes,
            "learnedPagefileFloorBytes": recovery.learned_pagefile_floor_bytes,
        },
    }
    if recovery_state_path:
        recovery_state_path.parent.mkdir(parents=True, exist_ok=True)
        recovery.save(recovery_state_path)
        result["recoveryStatePath"] = str(recovery_state_path)
    if envelope_state_path:
        envelope_state_path.parent.mkdir(parents=True, exist_ok=True)
        envelope.save(envelope_state_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("task_dir", type=Path)
    parser.add_argument("--model", default="qwen3:1.7b")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--recovery-state", type=Path, default=None,
                        help="Persist learned admission floors across task runs")
    parser.add_argument("--context-tokens", type=int, default=4096)
    parser.add_argument("--context-ladder", default=None,
                        help="Comma-separated fallback contexts, e.g. 4096,512")
    parser.add_argument("--think", action="store_true")
    parser.add_argument("--envelope-state", type=Path, default=None)
    args = parser.parse_args()
    ladder = [int(value) for value in args.context_ladder.split(",")] if args.context_ladder else None
    print(json.dumps(run_task(args.task_dir, args.model, args.output, args.recovery_state,
                              args.context_tokens, ladder, args.think,
                              args.envelope_state), indent=2))
