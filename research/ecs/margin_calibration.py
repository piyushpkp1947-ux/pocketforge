"""Derive a conservative learned-floor margin from paired observations."""

from __future__ import annotations


def recommend_margin(
    failures: list[tuple[int, int]],
    successes: list[tuple[int, int]],
    safety_bytes: int = 1,
) -> int:
    """Return the largest margin that stays below every paired success gap.

    A failure floor is ``failure + margin``. The recommendation therefore
    preserves every recorded success while remaining above each failure. With
    no paired observations, return zero rather than inventing evidence.
    """
    if not failures or not successes:
        return 0
    gaps = [
        min(success_physical - failure_physical,
            success_pagefile - failure_pagefile)
        for failure_physical, failure_pagefile in failures
        for success_physical, success_pagefile in successes
    ]
    return max(0, min(gaps) - safety_bytes)


if __name__ == "__main__":
    print(recommend_margin([(1_700_000_000, 2_000_000_000)],
                           [(1_980_000_000, 2_300_000_000)]))
