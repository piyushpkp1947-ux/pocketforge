# Corrected T01 validation

After source selection was changed to follow the module imported by the test,
Qwen2.5-Coder 1.5B completed T01 successfully at 512 context tokens.

- Initial output contained production code plus copied tests and was rejected
  by the contamination guard.
- The second repair returned only `add_positive` and passed all 4 tests.
- Total session duration: 21.147 seconds.
- Available headroom: approximately 32.0 GB.
- `resourceDeferred=false`.

This confirms the previous T01 failure was a verifier source-selection bug, not
a model-quality failure.
