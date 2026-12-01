# PocketForge safety invariants

## Invariant S1 — rejected pair means no model launch

For a loaded envelope `E`, model `m`, context `c`, and observed headroom `h`:

```text
if E.admit(m, c, h) == false
then call_ollama_http(m, ..., c) is not executed.
```

This is enforced by the admission branch in `integrated_runner.run_task` and
tested by `test_admission_invariant.py` and
`test_envelope_matrix_invariant.py`. The matrix covers two models and two
contexts; the forbidden-call spies observe zero invocations.

## Invariant S2 — repair cannot bypass resource admission

For repair floor `F` and current headroom `h`:

```text
if h.physical < F or h.pagefile < F
then verifier_repair.repair records resourceDeferred=true
     and does not call the model.
```

The invariant is tested with a mocked low-headroom probe and persisted recovery
state. Resource deferral is reported separately from semantic failure.

## Invariant S3 — learned floors do not permanently ban recovery

After an allocation failure at `f`, the learned floor is `f + margin`. A later
observation above that floor may be admitted, while observations below it are
deferred. The synthetic margin sweep and probationary re-entry evaluation test
this behavior.

## Scope and limitations

These are controller invariants, not claims that the model will produce correct
code. Correctness remains empirically measured through syntax checks and
targeted tests. The invariants assume the local process is the sole caller of
the wrapped model API; external processes can still consume memory outside the
controller's observation.
