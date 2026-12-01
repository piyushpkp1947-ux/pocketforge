# Corrected cross-model task matrix

The matrix below uses only records whose verifier source-selection path is now
known to be correct. T01's earlier Qwen2.5-Coder failure is excluded because
the verifier selected `calc_candidate.py` while the tests imported `calc.py`.

| Task | Qwen3 1.7B | Qwen2.5-Coder 1.5B | Evidence note |
|---|---|---|---|
| T01 add-positive | pass (baseline) | **pass after one guarded repair** | Qwen2.5-Coder first emitted tests; contamination guard rejected it, second repair passed 4 tests. |
| T02 discount | pass (baseline) | pass | Direct verified success. |
| T03 slug | fail | fail | Both models remain semantically incorrect despite safety gates and context/prompt ablations. |
| T04 average | pass | pass | Both passed at 512 context without repair. |
| T05 unique | fail | pass | Qwen2.5-Coder produced a set-backed first-seen implementation; Qwen3 stagnated. |

## Summary

- Qwen3: 3/5 task-level successes in the corrected single-run matrix.
- Qwen2.5-Coder: 4/5 task-level successes in the corrected single-run matrix.
- T03 is the only shared semantic failure.
- No corrected failure was caused by memory admission; hosted runs had roughly
  16–32 GB available headroom.

These are small-sample task-level observations, not a benchmark ranking. The
research contribution is the controller and its evidence separation: resource
admission, output validity, semantic correctness, and harness integrity are
measured as distinct outcomes.
