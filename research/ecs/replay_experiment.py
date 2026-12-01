"""Deterministic replay for failure-calibrated admission hypotheses.

This is not a live-model benchmark.  It evaluates controller behavior on an
explicit trace so that the claim is falsifiable before spending scarce RAM on
more Ollama launches.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json

from recovery import Admission, RecoveryController


@dataclass(frozen=True)
class Event:
    name: str
    physical: int
    pagefile: int
    succeeds_if_called: bool


class UngatedController(RecoveryController):
    """Control condition: no admission floors and no post-failure learning."""

    def observe(self, *, allocation_failed: bool, available_physical_bytes: int | None = None,
                available_pagefile_bytes: int | None = None) -> None:
        if allocation_failed:
            self.failures += 1
        else:
            self.failures = 0


def run(trace: list[Event], controller: RecoveryController) -> dict[str, int]:
    calls = deferrals = failures = successes = false_positive_deferrals = 0
    for event in trace:
        decision = controller.admit(event.physical, event.pagefile)
        if decision is not Admission.ALLOW:
            deferrals += 1
            if event.succeeds_if_called:
                false_positive_deferrals += 1
            controller.tick()
            continue
        calls += 1
        if event.succeeds_if_called:
            successes += 1
            controller.observe(allocation_failed=False)
        else:
            failures += 1
            controller.observe(
                allocation_failed=True,
                available_physical_bytes=event.physical,
                available_pagefile_bytes=event.pagefile,
            )
    return {
        "calls": calls,
        "deferrals": deferrals,
        "allocation_failures": failures,
        "verified_successes": successes,
        "false_positive_deferrals": false_positive_deferrals,
    }


def main() -> None:
    # The first event is the observed T01 failure. Later events are held-out
    # headroom states, deliberately labelled as outcomes for replay only.
    trace = [
        Event("observed_failure", 1_758_097_408, 2_018_025_472, False),
        Event("same_pressure_retry", 1_758_097_408, 2_018_025_472, False),
        Event("slightly_more_headroom", 1_900_000_000, 2_150_000_000, False),
        Event("held_out_safe", 2_300_000_000, 2_600_000_000, True),
        Event("held_out_safe_low_pagefile", 2_300_000_000, 2_200_000_000, True),
    ]
    ungated = UngatedController(physical_floor_bytes=0, pagefile_floor_bytes=0)
    static = RecoveryController(physical_floor_bytes=2_000_000_000, pagefile_floor_bytes=2_300_000_000)
    adaptive = RecoveryController(physical_floor_bytes=1_000_000_000, pagefile_floor_bytes=1_000_000_000)
    result = {
        "trace_is_synthetic_except_first_event": True,
        "ungated": run(trace, ungated),
        "static_floor": run(trace, static),
        "adaptive_after_failure": run(trace, adaptive),
    }
    out = Path("research/results/failure_calibrated_replay.json")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
