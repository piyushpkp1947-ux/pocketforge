"""Held-out replay metrics for context-specific safety envelopes."""

from __future__ import annotations

from dataclasses import dataclass
from context_envelope import ContextEnvelope
from monotonic_envelope import MonotonicContextEnvelope
from pareto_envelope import ParetoEnvelope


@dataclass(frozen=True)
class Observation:
    model: str
    context: int
    physical: int
    pagefile: int
    would_succeed: bool


def evaluate(seed: list[Observation], held_out: list[Observation], margin: int = 128_000_000) -> dict[str, int]:
    envelope = ContextEnvelope(margin_bytes=margin)
    for item in seed:
        envelope.observe(item.model, item.context, item.physical, item.pagefile, item.would_succeed)
    prevented_failures = false_positive_deferrals = admitted_successes = admitted_failures = 0
    for item in held_out:
        admitted = envelope.admit(item.model, item.context, item.physical, item.pagefile)
        if admitted and item.would_succeed:
            admitted_successes += 1
        elif admitted and not item.would_succeed:
            admitted_failures += 1
        elif not admitted and item.would_succeed:
            false_positive_deferrals += 1
        elif not admitted:
            prevented_failures += 1
    return {
        "prevented_failures": prevented_failures,
        "false_positive_deferrals": false_positive_deferrals,
        "admitted_successes": admitted_successes,
        "admitted_failures": admitted_failures,
    }


def evaluate_global_floor(seed: list[Observation], held_out: list[Observation], margin: int = 128_000_000) -> dict[str, int]:
    failures = [item for item in seed if not item.would_succeed]
    floor_physical = max((item.physical for item in failures), default=0) + margin
    floor_pagefile = max((item.pagefile for item in failures), default=0) + margin
    prevented = false_positive = successes = admitted_failures = 0
    for item in held_out:
        admitted = item.physical >= floor_physical and item.pagefile >= floor_pagefile
        if admitted and item.would_succeed:
            successes += 1
        elif admitted:
            admitted_failures += 1
        elif item.would_succeed:
            false_positive += 1
        else:
            prevented += 1
    return {"prevented_failures": prevented, "false_positive_deferrals": false_positive,
            "admitted_successes": successes, "admitted_failures": admitted_failures}


def evaluate_monotonic(seed: list[Observation], held_out: list[Observation], margin: int = 128_000_000) -> dict[str, int]:
    envelope = MonotonicContextEnvelope(margin_bytes=margin)
    for item in seed:
        envelope.observe(item.model, item.context, item.physical, item.pagefile, item.would_succeed)
    prevented_failures = false_positive_deferrals = admitted_successes = admitted_failures = 0
    for item in held_out:
        admitted = envelope.admit(item.model, item.context, item.physical, item.pagefile)
        if admitted and item.would_succeed:
            admitted_successes += 1
        elif admitted and not item.would_succeed:
            admitted_failures += 1
        elif not admitted and item.would_succeed:
            false_positive_deferrals += 1
        else:
            prevented_failures += 1
    return {
        "prevented_failures": prevented_failures,
        "false_positive_deferrals": false_positive_deferrals,
        "admitted_successes": admitted_successes,
        "admitted_failures": admitted_failures,
    }


def evaluate_pareto(seed: list[Observation], held_out: list[Observation], margin: int = 128_000_000) -> dict[str, int]:
    envelope = ParetoEnvelope(margin_bytes=margin)
    for item in seed:
        envelope.observe(item.model, item.context, item.physical, item.pagefile, item.would_succeed)
    counts = {"prevented_failures": 0, "false_positive_deferrals": 0,
              "admitted_successes": 0, "admitted_failures": 0}
    for item in held_out:
        admitted = envelope.admit(item.model, item.context, item.physical, item.pagefile)
        if admitted and item.would_succeed:
            counts["admitted_successes"] += 1
        elif admitted:
            counts["admitted_failures"] += 1
        elif item.would_succeed:
            counts["false_positive_deferrals"] += 1
        else:
            counts["prevented_failures"] += 1
    return counts


if __name__ == "__main__":
    seed = [
        Observation("qwen3:1.7b", 4096, 1_622_151_168, 1_645_539_328, False),
        Observation("qwen3:1.7b", 512, 1_725_911_040, 1_830_416_384, True),
    ]
    held_out = [
        Observation("qwen3:1.7b", 4096, 1_700_000_000, 1_800_000_000, False),
        Observation("qwen3:1.7b", 512, 1_700_000_000, 1_800_000_000, True),
        Observation("qwen3:1.7b", 512, 1_000_000_000, 1_800_000_000, False),
    ]
    print({"context_specific": evaluate(seed, held_out),
           "global_floor": evaluate_global_floor(seed, held_out),
           "monotonic": evaluate_monotonic(seed, held_out),
           "pareto": evaluate_pareto(seed, held_out)})
