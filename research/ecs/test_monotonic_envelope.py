from monotonic_envelope import MonotonicContextEnvelope


def test_failure_transfers_upward_but_not_downward():
    env = MonotonicContextEnvelope(margin_bytes=10)
    env.observe("m", 512, 100, 100, False)
    assert not env.admit("m", 1024, 105, 105)
    # A smaller unseen context is not assumed safe without a success record.
    assert not env.admit("m", 256, 105, 105)


def test_success_transfers_downward_with_margin():
    env = MonotonicContextEnvelope(margin_bytes=10)
    env.observe("m", 1024, 100, 100, True)
    assert env.admit("m", 512, 95, 95)
    assert not env.admit("m", 512, 89, 95)


def test_unseen_context_after_calibration_is_not_fail_open():
    env = MonotonicContextEnvelope()
    env.observe("m", 512, 100, 100, True)
    assert not env.admit("m", 2048, 10_000, 10_000)


def test_empty_envelope_allows_first_calibration():
    assert MonotonicContextEnvelope().admit("m", 512, 0, 0)
