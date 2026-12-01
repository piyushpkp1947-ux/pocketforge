# Research checkpoint — 2026-12-01

## Current contribution

The prototype is a resource-aware coding controller for constrained local
models. It combines a per-model/context safety envelope, proactive context
fallback, bounded verifier repair, output/syntax gates, semantic-stagnation
detection, failure classification, and repair admission based on current and
learned memory floors.

## Evidence

- Local ECS regression suite: 64/64 passing.
- Distributed-bundle smoke test: the exact `research_remote_bundle.zip` was
  extracted into a clean workspace and its bundled ECS suite also passed
  61/61. Compute the external ZIP hash after download; the manifest leaves it
  null intentionally because embedding a ZIP's own hash is circular.
- Kaggle baseline (`qwen3:1.7b`, context 512): 8/15 successful task runs.
- Kaggle context ablation: difficult T03/T05 tasks remained 0/6 at both 512
  and 4096 contexts.
- Kaggle thinking pilots: 0/2; both timed out at approximately 90 seconds.
- Preemptive envelope fallback: four tasks reached the safe 512-token rung;
  two passed and two exposed model-quality failures without resource errors.
- Kaggle bounded repair: malformed T04 output was repaired; semantic T03 and
  T05 failures were not repaired within two attempts.
- Local model comparison: Qwen3 1.7B and Qwen2.5-Coder 1.5B both failed the
  malformed T04 repair under roughly 1.9 GB available physical memory.
- Local repair admission: a 2 GB floor correctly deferred another model call
  when available physical memory fell to roughly 1.2 GB.
- Margin sweep: 0, 128 MB, and 256 MB allowed the observed recovery point;
  512 MB unnecessarily deferred it. For the synthetic recovery point, the
  physical headroom delta supports a margin below approximately 280 MB, while
  the pagefile delta supports below approximately 300 MB.
- End-to-end local unsafe-envelope replay at 1.67 GB physical headroom
  produced `resource_gate_block` in 0.0 seconds with no model invocation.
- New Kaggle cross-model T04 run: Qwen3 1.7B passed in 15.482 s and
  Qwen2.5-Coder 1.5B passed in 12.706 s at 512 context tokens; neither was
  resource-deferred and neither needed repair. This is one-task feasibility
  evidence, not a general success-rate estimate.
- Difficult-task cross-model run: Qwen2.5-Coder passed T05 in 11.993 s while
  Qwen3 failed T05 with semantic stagnation; both models failed T03 despite
  roughly 30–32 GB available headroom. This separates model/output quality
  from memory admission and provides the first model-specific result in the
  hosted matrix.
- The observed T03 repair behavior motivated a new AST-backed contamination
  gate for production modules; the full local suite passes after this change.
- The next intervention adds plain-language behavioral contracts extracted from
  simple assertions, avoiding raw test-code exposure in low-context prompts.
- Qwen2.5-Coder's T01 run exposed a verifier-selection bug: the task contains
  both `calc_candidate.py` and the imported `calc.py`; repair verification was
  selecting the decoy. Source selection now follows the test import, with a
  regression test.
- Kaggle validation confirms the fix: Qwen2.5-Coder T01 passed on its second
  attempt after the first contaminated output was rejected. This result should
  replace the earlier false-negative T01 record in any model comparison.

## Claim boundary

These results support a reproducible controller design and a useful separation
between resource safety, patch validity, and semantic correctness. They do not
establish a world-first claim or general model ranking.

## Next experiment

Run the bundled remote validation cell with both Qwen3 1.7B and Qwen2.5-Coder
1.5B. The unresolved question is whether the controller's safety/repair policy
generalizes across models on a hosted runtime; local evidence alone cannot
answer that.
