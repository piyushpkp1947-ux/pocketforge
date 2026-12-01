from context_envelope import ContextEnvelope


def test_context_specific_success_does_not_inherit_larger_context_failure():
    env = ContextEnvelope(margin_bytes=100)
    env.observe("qwen", 4096, 1_000, 1_000, False)
    env.observe("qwen", 512, 800, 800, True)
    assert env.admit("qwen", 512, 800, 800)
    assert not env.admit("qwen", 4096, 1_050, 1_050)


def test_failed_context_can_reenter_probation_above_failure_floor():
    env = ContextEnvelope(margin_bytes=100)
    env.observe("qwen", 4096, 1_000, 1_000, False)
    assert env.admit("qwen", 4096, 1_101, 1_101)


def test_success_floor_prevents_low_headroom_launch():
    env = ContextEnvelope(margin_bytes=100)
    env.observe("qwen", 512, 1_000, 1_000, True)
    assert not env.admit("qwen", 512, 899, 1_000)


def test_unknown_context_is_deferred_after_calibration_exists():
    env = ContextEnvelope()
    env.observe("qwen", 512, 1_000, 1_000, True)
    assert not env.admit("other", 512, 2_000, 2_000)


def test_envelope_persists_observations(tmp_path):
    env = ContextEnvelope()
    env.observe("qwen", 512, 2_000, 2_000, True)
    path = tmp_path / "envelope.json"
    env.save(path)
    restored = ContextEnvelope.load(path)
    assert restored.admit("qwen", 512, 2_000, 2_000)
