"""Synthetic evaluation of fixed versus learned repair admission floors."""

from __future__ import annotations

from recovery import Admission, RecoveryController


TRACE = [
    ("low_retry", 1_800_000_000, 2_100_000_000, False),
    ("high_recovery", 1_980_000_000, 2_300_000_000, False),
    ("post_recovery_low", 1_900_000_000, 2_200_000_000, False),
]


def evaluate() -> dict[str, dict[str, int]]:
    learned = RecoveryController()
    # A prior native-allocation failure calibrates the learned floor.
    learned.observe(
        allocation_failed=True,
        available_physical_bytes=1_700_000_000,
        available_pagefile_bytes=2_000_000_000,
    )
    fixed_floor = 2_000_000_000
    result = {
        "learned": {"allowed": 0, "deferred": 0, "safe_blocks": 0},
        "fixed": {"allowed": 0, "deferred": 0, "safe_blocks": 0},
    }
    for _label, physical, pagefile, allocation_failed in TRACE:
        adaptive = learned.admit(physical, pagefile)
        fixed = (Admission.ALLOW if physical >= fixed_floor and pagefile >= fixed_floor
                 else Admission.DEFER)
        result["learned"]["allowed"] += int(adaptive is Admission.ALLOW)
        result["learned"]["deferred"] += int(adaptive is not Admission.ALLOW)
        result["fixed"]["allowed"] += int(fixed is Admission.ALLOW)
        result["fixed"]["deferred"] += int(fixed is not Admission.ALLOW)
        result["learned"]["safe_blocks"] += int(
            allocation_failed and adaptive is not Admission.ALLOW
        )
        result["fixed"]["safe_blocks"] += int(
            allocation_failed and fixed is not Admission.ALLOW
        )
        learned.observe(
            allocation_failed=allocation_failed,
            available_physical_bytes=physical,
            available_pagefile_bytes=pagefile,
        )
    return result


def sweep_margins() -> list[dict[str, int]]:
    """Measure recovery/deferral behavior across learned safety margins."""
    rows = []
    for margin in (0, 128_000_000, 256_000_000, 512_000_000):
        controller = RecoveryController(learning_margin_bytes=margin)
        controller.observe(
            allocation_failed=True,
            available_physical_bytes=1_700_000_000,
            available_pagefile_bytes=2_000_000_000,
        )
        allowed = int(controller.admit(1_980_000_000, 2_300_000_000) is Admission.ALLOW)
        rows.append({"margin_bytes": margin, "recovery_allowed": allowed,
                     "learned_physical_floor": controller.learned_physical_floor_bytes,
                     "learned_pagefile_floor": controller.learned_pagefile_floor_bytes})
    return rows


if __name__ == "__main__":
    print({"trace": evaluate(), "margin_sweep": sweep_margins()})
