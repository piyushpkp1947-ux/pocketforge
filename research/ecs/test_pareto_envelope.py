from pareto_envelope import ParetoEnvelope


def test_failure_dominance_blocks_only_low_both_resources():
    env = ParetoEnvelope(margin_bytes=10)
    env.observe("m", 512, 100, 200, False)
    env.observe("m", 512, 200, 100, True)
    assert not env.admit("m", 512, 105, 205)
    # High physical with adequate pagefile is not dominated by the failure;
    # the success point authorizes it.
    assert env.admit("m", 512, 200, 205)


def test_unseen_pair_after_calibration_fails_closed():
    env = ParetoEnvelope(margin_bytes=10)
    env.observe("m", 512, 100, 100, True)
    assert not env.admit("m", 512, 0, 10_000)


def test_empty_envelope_allows_first_calibration():
    assert ParetoEnvelope().admit("m", 512, 0, 0)


def test_opposing_failure_frontier_exposes_naive_dominance_gap():
    env = ParetoEnvelope(margin_bytes=1000)
    env.observe("m", 512, 1000, 5000, False)  # pagefile-limited failure
    env.observe("m", 512, 5000, 1000, False)  # physical-limited failure
    env.observe("m", 512, 3500, 3500, True)
    # An intermediate point is dominated by neither failure, so the prototype
    # admits it. This is a deliberate counterexample: the naïve Pareto rule is
    # not a safety guarantee when failure causes can be disjunctive.
    assert env.admit("m", 512, 3000, 3000)
