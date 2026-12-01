"""Conservative cross-context safety envelope experiment.

This is deliberately separate from ContextEnvelope: it tests whether a
failure at a smaller context can safely constrain larger contexts for the same
model, without claiming that context memory is perfectly monotone.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MonotonicContextEnvelope:
    margin_bytes: int = 128_000_000
    observations: dict[str, list[dict[str, int | bool]]] = field(default_factory=dict)

    def observe(self, model: str, context_tokens: int, physical: int,
                pagefile: int, succeeded: bool) -> None:
        self.observations.setdefault(model, []).append({
            "context": int(context_tokens), "physical": int(physical),
            "pagefile": int(pagefile), "succeeded": bool(succeeded)
        })

    def admit(self, model: str, context_tokens: int, physical: int,
              pagefile: int) -> bool:
        records = self.observations.get(model, [])
        if not records:
            return not self.observations

        # A failure at context c is transferred only upward (larger requests
        # cannot be safer under the monotonic hypothesis).  A success is
        # transferred only downward and retains a guard margin.
        lower_or_equal_failures = [
            r for r in records if not r["succeeded"] and r["context"] <= context_tokens
        ]
        if lower_or_equal_failures:
            floor_physical = max(r["physical"] for r in lower_or_equal_failures) + self.margin_bytes
            floor_pagefile = max(r["pagefile"] for r in lower_or_equal_failures) + self.margin_bytes
            if physical < floor_physical or pagefile < floor_pagefile:
                return False

        higher_or_equal_successes = [
            r for r in records if r["succeeded"] and r["context"] >= context_tokens
        ]
        if higher_or_equal_successes:
            floor_physical = max(0, min(r["physical"] for r in higher_or_equal_successes) - self.margin_bytes)
            floor_pagefile = max(0, min(r["pagefile"] for r in higher_or_equal_successes) - self.margin_bytes)
            return physical >= floor_physical and pagefile >= floor_pagefile

        # No evidence transfers safely to this context.  Fail closed after
        # calibration rather than allowing an unseen context through.
        return False
