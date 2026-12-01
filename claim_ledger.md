# Research claim ledger

> This is a chronological development ledger. Earlier entries record
> provisional observations made before later harness fixes and should not be
> read as the final benchmark. The corrected current summary is in
> `RESULTS.md` and `research/results/remote_model_matrix_corrected_20261201.md`.

Updated 2026-11-30.

## Established

- On this 8 GB Windows laptop, a fixed 1 GB physical-memory admission floor
  admitted an Ollama launch that failed while allocating a 62.9 MB native CPU
  buffer.
- A controller can persist a learned floor and change the same observed
  headroom from `allow` before failure to `defer` after failure.
- A live paired probe reproduced this across separate runner processes: the
  first Ollama call failed with a 469.8 MB KV-cache allocation error at about
  1.62 GB physical/1.65 GB pagefile headroom; the next invocation loaded the
  persisted state and deferred before starting Ollama.
- A live configuration-recovery probe then used the same Qwen3 1.7B model and
  T01 task with a 512-token context. It completed in 37.6 seconds and passed
  pytest, whereas the normal 4096-token configuration had just failed native
  allocation. This is an initial recovery signal, not yet a controlled
  throughput comparison.
- The fallback is now automatic: on a fresh state, the runner attempted 4096
  context, observed native allocation failure, retried at 512, and passed T01
  pytest in 59.8 seconds. The trace records `context_fallback_512` and the
  learned floors persist afterward.
- T02 independently repeated the same automatic fallback and passed pytest in
  54.3 seconds. T04 was correctly deferred when physical/pagefile headroom
  fell below the static floor. T03 produced no result file on two attempts,
  with the second depleting pagefile headroom; T05 reached the runner but the
  host OOM'd before a result record. None are counted as quality failures.
- The implementation and replay tests pass (16 tests).
- A context-budget estimator now parses native allocation sizes and derives a
  safety-padded fallback estimate instead of hard-coding 512 tokens. It is
  integrated into the runner's result record and unit-tested, but has not yet
  been validated against additional live tasks.
- The complete five-task 512-context matrix scored 2/5 (40%), below the frozen
  3/5 (60%) baseline. This falsifies context fallback as a coding-quality
  improvement; it remains a safety/recoverability intervention only.
- A bounded verifier-led repair at 512 context failed to rescue either T03 or
  T05 after the extractor was corrected. The repair variant is rejected for
  this model and budget.
- A reasoning-enabled 512-context T03 attempt produced no result record and
  caused severe memory pressure; reasoning mode is rejected as a rescue path
  under the current 8 GB envelope.
- A 986 MB Qwen2.5-Coder 1.5B model was installed; its 512-context T03 run
  still failed semantic verification, while T05 produced no result record
  under the resulting memory pressure. Model substitution is not yet a rescue.
- A targeted Qwen2.5-Coder T04 run also produced no record and drove headroom
  below 0.65 GB. Model routing is rejected as a safe rescue without stronger
  host admission measurement.
- Qwen2.5-Coder at 1024 context still failed T03 with the same semantic error
  (73.5 seconds), so extra context did not rescue quality.
- A direct Windows `VirtualAlloc` probe for the previously failed 469.8 MB
  buffer succeeded under comparable headroom, falsifying the idea that one
  contiguous allocation probe alone predicts Ollama startup.
- A consolidated resource-boundary table now shows the same 512-context
  envelope supports execution on some tasks and semantic failure on others;
  the resource controller is therefore a safety mechanism, not a quality
  predictor. The ECS suite passes 24 tests.
- A context-specific envelope prototype now persists observations by
  model/context. Replaying the real Qwen3 failure/success pair correctly
  rejects 4096 while admitting 512 at a shared intermediate headroom. It is
  unit-tested (26 total) but not yet live-validated as a policy.
- The envelope is now integrated into the runner; a seeded gate-only probe
  blocked Qwen3 4096 before an Ollama call. This validates integration, not
  cross-task safety or productivity.
- A success-derived lower floor was added after a live low-headroom audit; the
  envelope now blocks 512 at ~1.01 GB when its lowest recorded success was
  ~1.73 GB. A held-out replay evaluator now reports prevented failures and
  false-positive deferrals separately. Its global-floor ablation shows one
  fewer false-positive deferral on the illustrative trace. The suite passes
  29 tests; this remains replay evidence.

- Unknown model/context pairs now defer after calibration exists, preventing
  unsafe cross-model extrapolation. The suite passes 30 tests.

## Not established

- No live comparison demonstrates higher verified coding-task completion per
  hour, lower wall-clock cost than a successful 4096-context run, or transfer
  to a new workload.
- No novelty claim is made for memory-aware admission in general; prior work
  already covers that broader category.
- The 256 MB learned margin is a heuristic, not a theoretically justified
  estimator.

## Candidate contribution

Failure-calibrated, persistent admission for CPU-local coding agents on
severely memory-constrained Windows hosts. This remains a hypothesis until a
held-out live sequence beats ungated and static-floor baselines without an
unacceptable false-positive deferral rate.

## Corrected cross-model update (2026-12-01)

- The hosted five-task task-level matrix, after fixing source selection, is
  Qwen3 3/5 and Qwen2.5-Coder 4/5. T03 is the only shared semantic failure.
- The Qwen2.5-Coder T01 failure was a harness false negative: the verifier
  selected `calc_candidate.py` although tests imported `calc.py`. Following the
  test import corrected the result; the model passed on its second guarded
  repair.
- AST contamination checks blocked test functions and module-level assertions
  from being executed as production repairs. A compact prompt and structured
  behavioral contracts improved output hygiene but did not solve T03.
- 65 local ECS tests pass after these changes.
