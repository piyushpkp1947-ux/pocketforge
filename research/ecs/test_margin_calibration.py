from margin_calibration import recommend_margin


def test_recommend_margin_stays_below_success_gap():
    assert recommend_margin(
        [(1_700, 2_000)], [(1_980, 2_300)], safety_bytes=1
    ) == 279


def test_recommend_margin_requires_observations():
    assert recommend_margin([], [(2_000, 2_000)]) == 0
    assert recommend_margin([(1_000, 1_000)], []) == 0
