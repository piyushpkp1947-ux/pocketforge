# PocketForge Measurement Protocol v0

## Scope

This protocol evaluates local coding systems on the Dell Inspiron 15 3511 recorded in `research/environment/hardware_inventory_2026-11-30.md`. It covers resource feasibility first; it does not yet make an intelligence or novelty claim.

## Pre-run conditions

1. Record the model file SHA-256, model name, quantization, runtime version, context limit, thread count, and power mode.
2. Record available physical RAM, committed memory, pagefile use, free space on the model volume, and active foreground applications.
3. Close nonessential programs. VS Code must be explicitly marked either **open** or **closed**.
4. Disconnect all inference-related network access for an official local run.
5. Start one fresh model process per task. Do not retain a previous task's KV cache.

## Official resource budget

- Hardware ceiling: 7.74 GiB usable physical RAM.
- Initial usability ceiling: no out-of-memory failure and no sustained hard paging while the coding editor and selected runtime mode are active.
- Context budget: declared per configuration; never changed after a task set is frozen.
- Time, tool-call, output-token, and repair-iteration limits: declared before each experiment batch.

## Required observations per run

| Category | Record |
|---|---|
| Task outcome | hidden-test/build/lint/type-check result; patch identifier; failure type |
| Resources | peak process working set, peak committed memory, available RAM low-water mark, pagefile/hard-fault evidence |
| Speed | load time, time to first token, generation rate when available, end-to-end task duration |
| Configuration | runtime/model hash/quantization/context/threads/prompt/retrieval bytes/tool limits |
| Trace | retrieval identifiers, tool commands and exit codes, model output, test output |

## Reliability rules

- An OOM, crash, timeout, or sustained paging event counts as a failed run.
- Raw logs must be stored before aggregation.
- Do not exclude failed runs from averages or success rates.
- Baseline and candidate receive the same task set, model family, time limit, tool permissions, and maximum retrieved-context budget unless the variable is explicitly under study.

## Immediate open engineering need

Create a reliable Windows collector for official resource metrics. The default PowerShell performance-counter call failed in the sandbox; the collector will use the host-visible APIs that can be validated against Task Manager or Windows Performance Recorder.
