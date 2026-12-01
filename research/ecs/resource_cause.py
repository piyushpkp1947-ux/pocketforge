"""Heuristic resource-limitation labels for future failure calibration.

The label is intentionally marked heuristic: Windows allocation failures do
not expose a complete causal trace. It is useful for stratifying observations
before attempting a cause-conditioned envelope.
"""

from __future__ import annotations


def classify_limiting_resource(available_physical: int, available_pagefile: int,
                               *, physical_floor: int = 1_000_000_000,
                               pagefile_floor: int = 1_000_000_000) -> tuple[str, float]:
    if available_physical < 0 or available_pagefile < 0:
        return "unknown", 0.0
    physical_ratio = available_physical / max(physical_floor, 1)
    pagefile_ratio = available_pagefile / max(pagefile_floor, 1)
    gap = abs(physical_ratio - pagefile_ratio)
    confidence = min(1.0, gap / max(physical_ratio, pagefile_ratio, 1e-9))
    if confidence < 0.10:
        return "balanced", confidence
    return ("physical" if physical_ratio < pagefile_ratio else "pagefile"), confidence
