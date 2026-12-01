# Remote cross-model validation — difficult tasks

All runs used the same hosted runtime, 512-token context, `think=false`, and
the same bounded two-attempt repair policy.

| Task | Qwen3 1.7B | Qwen2.5-Coder 1.5B | Interpretation |
|---|---|---|---|
| T03 slug | failed | failed | Both initial patches handled whitespace only; Qwen3 repair timed out, while Qwen2.5-Coder emitted tests instead of the source patch. |
| T05 unique | failed | passed (11.993 s) | Qwen3 repeated the adjacent-only implementation and triggered semantic stagnation; Qwen2.5-Coder produced a set-backed first-seen implementation that passed. |

Neither failure was caused by memory admission: all runs had roughly 30–32 GB
available headroom and `resourceDeferred=false`. The failures are therefore
model/output-quality failures under the current prompt and repair budget, not
host-capacity failures.

Combined with T04, the current remote matrix is:

- Qwen3: T04 pass, T03 fail, T05 fail.
- Qwen2.5-Coder: T04 pass, T03 fail, T05 pass.

This is evidence that the controller exposes model-specific quality behavior
while preserving resource safety. It is not yet a general benchmark or a
claim that either model is universally better.

## Guard follow-up

After adding the AST contamination gate, both T03 repair attempts were rejected
as `test_contamination` rather than executed. Qwen3 returned a test function;
Qwen2.5-Coder returned a full module containing test functions. This converts a
previously ambiguous bad patch into an explicit format/interface failure and
prevents test code from being treated as a production repair.

A follow-up contamination-aware prompt changed Qwen2.5-Coder's output shape,
but it inserted top-level `assert` test cases instead. The guard is therefore
being extended to reject module-level assertions as well; this is evidence of
adaptive safety hardening, not a successful T03 repair.

## Three-attempt ablation

Increasing the repair budget from two to three attempts did not improve T03:
Qwen3 produced syntax-invalid repairs on all three attempts, while
Qwen2.5-Coder repeated a contaminated test-bearing repair on all three. This
supports keeping the bounded budget conservative; more retries consumed time
without increasing verified correctness.

## Compact-prompt ablation

Removing the full pytest traceback improved Qwen3's repair format: it produced
valid production code on both attempts, but still failed the punctuation case
and repeated the same semantic mistake. Qwen2.5-Coder continued to emit
test-contaminated code on both attempts. Prompt compaction therefore improved
output validity for one model without solving T03 semantics.

## Structured-contract ablation

The contract-only prompt did not improve T03. Qwen3 repeated its whitespace-only
implementation on both attempts; Qwen2.5-Coder first emitted contaminated test
code, then repeated the same implementation. Both runs ended in semantic
stagnation. The result rules out prompt-format reduction as a sufficient fix;
the remaining gap is behavioral reasoning or model capability.

## Context ablation

Running both models at 4096 tokens with fallback to 512 did not improve T03.
Qwen3 repeated the same whitespace-only implementation; Qwen2.5-Coder removed
punctuation but left repeated hyphens unchanged after a clean second attempt.
The evidence therefore points away from context length as the primary bottleneck
for this task.
