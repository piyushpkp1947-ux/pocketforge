# PocketForge results

## Practical result

PocketForge makes local coding inference fail-safe on a memory-constrained
host. It does not promise that a small model writes correct code; it guarantees
that known-unsafe model/context launches and repair retries are explicitly
deferred rather than silently exhausting the machine.

## Verified locally

- 65 ECS tests pass.
- Rejected model/context pairs invoke the model API zero times.
- Unsafe repair admission records `resourceDeferred=true`.
- Learned floors permit evidence-supported recovery while blocking lower
  headroom retries.
- The one-command safe session persists envelope and recovery state.

## Verified remotely

- Qwen3 1.7B baseline: 8/15 task runs passed at 512 context.
- Context 4096 did not repair the two difficult semantic tasks.
- Thinking mode timed out in both pilot runs.
- Preemptive fallback reached 512 on four tasks without resource failures.
- Bounded repair fixed a malformed output but not the two semantic failures.
- Cross-model T04: both Qwen3 1.7B and Qwen2.5-Coder 1.5B passed.
- Cross-model difficult tasks: Qwen2.5-Coder passed T05; Qwen3 failed T05
  with semantic stagnation; both models failed T03. These runs had ample
  headroom, so the failures were not memory-admission failures.
- Corrected T01 validation: Qwen2.5-Coder passed after the verifier rejected
  one contaminated output and then accepted a clean repair, confirming the
  earlier T01 failure was a harness bug.
- Corrected five-task matrix: Qwen3 completed 3/5 tasks and Qwen2.5-Coder
  completed 4/5; T03 is the only shared semantic failure. These are task-level
  observations, not a general model ranking.
- Added a production-source contamination gate that rejects repair outputs
  containing embedded `test_*` functions, addressing the observed T03 repair
  failure mode.
- Added structured behavioral-contract extraction so low-context repairs receive
  expected input/output constraints without raw test code.
- Fixed verifier source selection for tasks containing both a production module
  and a `*_candidate.py` decoy; T01 exposed this as a false repair failure.

## Honest status

This is a real, reusable contribution with controller-level invariants and
remote cross-model feasibility evidence. A world-first claim is not yet
justified. The next useful experiment is targeted T03 repair/prompt ablation,
because it is the only task both models currently fail.
