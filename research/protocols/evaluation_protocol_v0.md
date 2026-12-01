# PocketForge Frozen Evaluation Protocol v0

## Research question

Can an offline local coding system constrained to this 8 GB Windows laptop solve more verified repository-level tasks than a naive local small-model system while staying usable?

## Pre-registered H1 success criterion

The full candidate system must improve hidden-test pass rate by **at least 15 percentage points** over the strongest equal-budget retrieval baseline, with paired bootstrap 95% confidence intervals reported, while avoiding OOM and sustained paging in official runs. This threshold may be revised only before the hidden set is created and must be recorded with a reason.

## Fixed comparison variants

| ID | Variant | Purpose |
|---|---|---|
| A | One-shot local model with issue and manually selected files | Minimal model-only baseline |
| B | Same model with static lexical/semantic top-k retrieval | Generic local retrieval baseline |
| C | Same model with code-graph retrieval | Graph-aware retrieval baseline |
| D | C plus verified episodic memory | Isolates durable-memory effect |
| E | D plus staged test/lint/build repair | Full PocketForge candidate |
| F | Conditional: larger 7B local model with static retrieval | Tests whether naïvely increasing model size beats system design; omit if it violates usability rules |

All variants use the same base-model family, quantization, time limit, output-token cap, tool permissions, and retrieved-byte ceiling unless that variable is explicitly being studied.

## Task sets

1. **Development set:** 20 small mutation tasks. Used only to develop the harness and choose stable configurations.
2. **Frozen hidden set:** target 40–60 tasks from repositories selected before candidate implementation. Reference patch, hidden tests, issue source, and git history must not be available to the agent.
3. **External disclosed check:** a small fixed subset of SWE-bench Verified or RepoBench, explicitly labelled supplementary because benchmark contamination is possible.

Task strata: single-file repair, multi-file API change, failing-test repair, configuration/dependency fix, and small feature task.

## Anti-leakage rules

- Remove `.git`, remote URLs, issue/PR references, reference commits, and hidden-test files from the agent-visible tree.
- Disable network access for official runs.
- Search the visible tree for task wording and reference-patch fragments before freezing it.
- Do not modify frozen tasks, prompts, retrieval policy, or acceptance criteria after candidate hidden-evaluation results are observed.

## Per-run limits (to finalize after feasibility sweep)

| Limit | Initial value | Status |
|---|---:|---|
| Physical memory | 7.74 GiB usable | Fixed hardware condition |
| Model processes | 1 | Fixed |
| Context window | 4K–8K tokens | Select and freeze after feasibility sweep |
| Repair iterations | 2 | Select and freeze after feasibility sweep |
| Network | Off | Fixed for official evaluation |
| Time per task | TBD | Freeze before hidden evaluation |
| Tool calls per task | TBD | Freeze before hidden evaluation |

## Measurements

- **Correctness:** hidden tests, build/lint/type-check, unrelated-test regressions, and blind patch relevance review where feasible.
- **Resources:** peak working set, committed memory, available-RAM low water mark, hard faults/pagefile activity, CPU use, and optional external joules/task.
- **Speed:** model-load time, time to first token, tokens/sec when supported, task completion duration, median and P90.
- **Traceability:** model/runtime hashes, prompt, retrieved bytes/IDs, tool commands/exit codes, patches, and raw verifier output.

## Repetition and analysis

- Run each stochastic variant 3–5 times per task using recorded seeds.
- Randomize task order separately per variant.
- Report pass@1/pass@k, paired bootstrap confidence intervals, and McNemar's test where applicable.
- Count crash, OOM, timeout, or sustained paging as failure; never silently remove them.
- Report medians and P90 resource/latency values, not only best runs.

## Stop criteria

- Stop a configuration if it repeatedly OOMs, renders Windows unusable, or cannot meet the predeclared interaction threshold.
- Reject the associated hypothesis if the candidate fails the frozen comparison; preserve raw results and negative findings.

## Feasibility evidence already collected

The first matched Qwen3 1.7B reasoning-mode pair is recorded in `research/results/reasoning_mode_ab_test_2026-11-30.md`. It is a feasibility constraint only, not a contribution: `think=true` generated 243 tokens versus 17 for `think=false` on the same trivial coding prompt, with both outputs correct.
