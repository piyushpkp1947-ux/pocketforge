"""Small local context-memory feasibility sweep."""

from __future__ import annotations

import json
import time
from pathlib import Path

from integrated_runner import call_ollama_http


def main() -> None:
    rows = []
    for context in (1024, 2048, 4096):
        started = time.perf_counter()
        response, error, code = call_ollama_http(
            "qwen3:1.7b",
            "Return exactly READY",
            timeout_seconds=90,
            context_tokens=context,
            keep_alive="0s",
        )
        rows.append({
            "contextTokens": context,
            "durationSeconds": round(time.perf_counter() - started, 3),
            "returnCode": code,
            "response": response,
            "error": error,
            "success": bool(response.strip()) and code == 0,
        })
        print(rows[-1])
    Path("research/results/context_sweep_qwen3_1_7b.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
