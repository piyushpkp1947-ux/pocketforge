"""Replay permanent-ban versus failure-floor probation on natural observations."""

from __future__ import annotations

from context_envelope import ContextEnvelope


def evaluate() -> dict[str, dict[str, int]]:
    # Natural observations from the live boundary probe and the subsequent
    # low-headroom defer. Labels are kept explicit; this is not synthetic data.
    failure = (1_622_151_168, 1_645_539_328)
    success = (2_196_852_736, 2_593_005_568)
    low = (1_566_867_456, 2_148_229_120)

    probation = ContextEnvelope(margin_bytes=128_000_000)
    probation.observe("qwen3:1.7b", 4096, *failure, False)
    probation.observe("qwen3:1.7b", 4096, *success, True)
    probation_results = {
        "admit_high_success": int(probation.admit("qwen3:1.7b", 4096, *success)),
        "admit_low_headroom": int(probation.admit("qwen3:1.7b", 4096, *low)),
    }

    permanent_results = {"admit_high_success": 0, "admit_low_headroom": 0}
    return {"probationary_floor": probation_results, "permanent_ban": permanent_results}


if __name__ == "__main__":
    print(evaluate())
