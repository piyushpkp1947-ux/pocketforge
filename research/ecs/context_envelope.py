"""Empirical per-model/context safety envelopes.

Unlike one global learned floor, this keeps separate observations for each
model and context budget. It is an experimental policy, not a guarantee.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path


@dataclass
class ContextEnvelope:
    margin_bytes: int = 128_000_000
    observations: dict[str, list[dict[str, int | bool]]] = field(default_factory=dict)

    def _key(self, model: str, context_tokens: int) -> str:
        return f"{model}|{context_tokens}"

    def observe(self, model: str, context_tokens: int, physical: int,
                pagefile: int, succeeded: bool) -> None:
        self.observations.setdefault(self._key(model, context_tokens), []).append({
            "physical": int(physical), "pagefile": int(pagefile), "succeeded": bool(succeeded)
        })

    def admit(self, model: str, context_tokens: int, physical: int, pagefile: int) -> bool:
        records = self.observations.get(self._key(model, context_tokens), [])
        if not records:
            # An observed envelope must not silently generalize to an unseen
            # model/context pair. An entirely empty envelope is permissive so
            # the first run can calibrate it.
            return not self.observations
        failures = [r for r in records if not r["succeeded"]]
        successes = [r for r in records if r["succeeded"]]
        if failures:
            floor_physical = max(int(r["physical"]) for r in failures) + self.margin_bytes
            floor_pagefile = max(int(r["pagefile"]) for r in failures) + self.margin_bytes
            if physical < floor_physical or pagefile < floor_pagefile:
                return False
        if successes:
            # Require a conservative margin below the lowest observed success;
            # a success at high headroom must not authorize an unsafe low-
            # headroom launch merely because no failure was recorded there.
            floor_physical = max(0, min(int(r["physical"]) for r in successes) - self.margin_bytes)
            floor_pagefile = max(0, min(int(r["pagefile"]) for r in successes) - self.margin_bytes)
            return physical >= floor_physical and pagefile >= floor_pagefile
        # A known-failed context may be retried in a probationary regime once
        # both resources clear the learned failure floor. Permanently banning
        # it would prevent the envelope from learning recovery at higher
        # headroom and would turn one transient failure into a hard ban.
        return bool(failures)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps({"margin_bytes": self.margin_bytes,
                                          "observations": self.observations}, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "ContextEnvelope":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(margin_bytes=int(data["margin_bytes"]), observations=data["observations"])
