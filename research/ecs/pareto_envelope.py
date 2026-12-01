"""Two-resource Pareto envelope for allocation-failure admission.

The current controller combines independent physical/pagefile maxima. This
experiment preserves observed resource trade-offs instead: a failure blocks a
request only when the current (physical, pagefile) vector is dominated by that
failure plus a guardband. It is a research prototype, not a safety guarantee.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ParetoEnvelope:
    margin_bytes: int = 128_000_000
    observations: dict[str, list[dict[str, int | bool]]] = field(default_factory=dict)

    def observe(self, model: str, context_tokens: int, physical: int,
                pagefile: int, succeeded: bool) -> None:
        key = f"{model}|{context_tokens}"
        self.observations.setdefault(key, []).append({
            "physical": int(physical), "pagefile": int(pagefile),
            "succeeded": bool(succeeded)
        })

    def admit(self, model: str, context_tokens: int, physical: int,
              pagefile: int) -> bool:
        records = self.observations.get(f"{model}|{context_tokens}", [])
        if not records:
            return not self.observations

        # Block only if an observed failure dominates the current vector. This
        # avoids combining physical headroom from one failure with pagefile
        # headroom from another unrelated failure.
        for r in records:
            if (not r["succeeded"] and
                    physical < r["physical"] + self.margin_bytes and
                    pagefile < r["pagefile"] + self.margin_bytes):
                return False

        successes = [r for r in records if r["succeeded"]]
        if successes:
            # Require one observed success point to dominate the current point
            # after its guardband; otherwise fail closed after calibration.
            return any(
                physical >= max(0, r["physical"] - self.margin_bytes) and
                pagefile >= max(0, r["pagefile"] - self.margin_bytes)
                for r in successes
            )
        return False
