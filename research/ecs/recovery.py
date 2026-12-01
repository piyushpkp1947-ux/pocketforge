"""Recovery-aware admission control for repeated local inference."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path


class Admission(str, Enum):
    ALLOW = "allow"
    DEFER = "defer"
    COOLDOWN = "cooldown"


@dataclass
class RecoveryController:
    physical_floor_bytes: int = 1_000_000_000
    pagefile_floor_bytes: int = 1_000_000_000
    cooldown_failures: int = 2
    cooldown_ticks: int = 2
    learning_margin_bytes: int = 256_000_000
    failures: int = 0
    cooldown_remaining: int = 0
    learned_physical_floor_bytes: int = 0
    learned_pagefile_floor_bytes: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "physical_floor_bytes": self.physical_floor_bytes,
            "pagefile_floor_bytes": self.pagefile_floor_bytes,
            "cooldown_failures": self.cooldown_failures,
            "cooldown_ticks": self.cooldown_ticks,
            "learning_margin_bytes": self.learning_margin_bytes,
            "failures": self.failures,
            "cooldown_remaining": self.cooldown_remaining,
            "learned_physical_floor_bytes": self.learned_physical_floor_bytes,
            "learned_pagefile_floor_bytes": self.learned_pagefile_floor_bytes,
        }

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "RecoveryController":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(**{key: int(value) for key, value in data.items()})

    def admit(self, available_physical_bytes: int, available_pagefile_bytes: int) -> Admission:
        if self.cooldown_remaining > 0:
            return Admission.COOLDOWN
        physical_floor = max(self.physical_floor_bytes, self.learned_physical_floor_bytes)
        pagefile_floor = max(self.pagefile_floor_bytes, self.learned_pagefile_floor_bytes)
        if available_physical_bytes < physical_floor or available_pagefile_bytes < pagefile_floor:
            return Admission.DEFER
        return Admission.ALLOW

    def observe(self, *, allocation_failed: bool, available_physical_bytes: int | None = None, available_pagefile_bytes: int | None = None) -> None:
        if allocation_failed:
            self.failures += 1
            if available_physical_bytes is not None:
                self.learned_physical_floor_bytes = max(
                    self.learned_physical_floor_bytes,
                    available_physical_bytes + self.learning_margin_bytes,
                )
            if available_pagefile_bytes is not None:
                self.learned_pagefile_floor_bytes = max(
                    self.learned_pagefile_floor_bytes,
                    available_pagefile_bytes + self.learning_margin_bytes,
                )
            if self.failures >= self.cooldown_failures:
                self.cooldown_remaining = self.cooldown_ticks
        else:
            self.failures = 0

    def tick(self) -> None:
        if self.cooldown_remaining > 0:
            self.cooldown_remaining -= 1


def compare_admission(controller: RecoveryController, physical: int, pagefile: int) -> str:
    """Stable string helper for experiment logs."""
    return controller.admit(physical, pagefile).value
