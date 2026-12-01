# PocketForge: Evidence-Gated Coding Inference on Memory-Constrained Hosts

## Abstract

PocketForge is a host-aware controller for local coding models running on
small-memory machines. Instead of treating a model call as always available,
it learns separate physical/pagefile floors for each model and context size,
rejects unsafe launches before inference, falls back to a safer context when
possible, and persists the evidence across tasks. A verifier layer then gates
syntax and tests, defers repair under memory pressure, and stops repeated
semantic repairs when the failing-test identity stagnates.

## What is contributed

1. A per-model/per-context envelope rather than one global memory threshold.
2. Proactive context fallback before native allocation is attempted.
3. A repair-admission gate coupled to current and learned memory floors.
4. Failure-class and stagnation signals that separate resource, formatting,
   and semantic failures.
5. A single-command laptop workflow with persisted envelope/recovery state.

## Current evidence

- 65 local regression tests pass.
- Remote baseline and ablation runs distinguish resource safety from model
  quality: fallback can preserve execution while semantic failures remain.
- A local unsafe-envelope replay produced a zero-second `resource_gate_block`
  without invoking the model.
- An automated invariant test now asserts that envelope rejection causes zero
  calls to the model API.
- Margin sweeps show that a 256 MB learned margin permits the observed recovery
  while 512 MB over-defers it.
- Corrected hosted matrix: Qwen3 completed 3/5 task-level runs and
  Qwen2.5-Coder completed 4/5. T03 is the only shared semantic failure; no
  corrected failure was caused by memory admission.
- The verifier rejects test contamination, module-level assertions, syntax
  errors, and repeated semantic stagnation before accepting a repair.
- A source-selection regression was fixed after a decoy `*_candidate.py` file
  caused a false T01 failure; the corrected Qwen2.5-Coder T01 run passed after
  one guarded retry.

## Claim boundary

This is a reproducible engineering/research contribution and a strong novelty
lead. It is not a world-first claim, nor a general model ranking. The evidence
supports a host-aware controller that separates safety, output validity,
semantic correctness, and harness integrity under constrained inference.
