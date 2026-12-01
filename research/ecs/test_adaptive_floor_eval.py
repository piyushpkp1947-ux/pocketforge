from adaptive_floor_eval import evaluate


def test_learned_floor_recovers_high_headroom_without_reopening_low_retry():
    result = evaluate()
    assert result["learned"]["allowed"] == 1
    assert result["learned"]["deferred"] == 2
    assert result["learned"]["safe_blocks"] == 0
    assert result["fixed"]["deferred"] == 3
    assert result["fixed"]["safe_blocks"] == 0
