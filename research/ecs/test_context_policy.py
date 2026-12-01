from context_policy import ContextBudgetPolicy


def test_parses_native_buffer_and_selects_context_fallback():
    policy = ContextBudgetPolicy()
    error = "failed to allocate CPU buffer of size 469762048"
    assert policy.learn_from_error(error, context_tokens=4096)
    assert policy.estimated_buffer(512) == 73_400_320
    assert policy.choose_fallback(1_000_000_000, 1_000_000_000) == 2048


def test_malformed_error_does_not_create_false_calibration():
    policy = ContextBudgetPolicy()
    assert not policy.learn_from_error("out of memory", context_tokens=4096)
    assert policy.choose_fallback(2_000_000_000, 2_000_000_000) is None
