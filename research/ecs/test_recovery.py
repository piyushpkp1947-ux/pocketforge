from recovery import Admission, RecoveryController, compare_admission
from pathlib import Path


def test_low_headroom_defers_before_call():
    controller = RecoveryController()
    assert compare_admission(controller, 900_000_000, 2_000_000_000) == Admission.DEFER.value


def test_repeated_allocation_failures_trigger_cooldown():
    controller = RecoveryController(cooldown_failures=2, cooldown_ticks=2)
    controller.observe(allocation_failed=True)
    assert controller.admit(2_000_000_000, 2_000_000_000) is Admission.ALLOW
    controller.observe(allocation_failed=True)
    assert controller.admit(2_000_000_000, 2_000_000_000) is Admission.COOLDOWN
    controller.tick()
    assert controller.admit(2_000_000_000, 2_000_000_000) is Admission.COOLDOWN
    controller.tick()
    assert controller.admit(2_000_000_000, 2_000_000_000) is Admission.ALLOW


def test_success_resets_failure_streak():
    controller = RecoveryController(cooldown_failures=2)
    controller.observe(allocation_failed=True)
    controller.observe(allocation_failed=False)
    controller.observe(allocation_failed=True)
    assert controller.cooldown_remaining == 0


def test_allocation_failure_learns_a_margin_above_observed_headroom():
    controller = RecoveryController()
    controller.observe(
        allocation_failed=True,
        available_physical_bytes=1_700_000_000,
        available_pagefile_bytes=2_000_000_000,
    )
    assert controller.admit(1_800_000_000, 2_100_000_000) is Admission.DEFER
    assert controller.learned_physical_floor_bytes == 1_956_000_000


def test_learned_margin_survives_process_restart():
    controller = RecoveryController()
    controller.observe(allocation_failed=True, available_physical_bytes=1_700_000_000, available_pagefile_bytes=2_000_000_000)
    path = Path("research/results/_test_recovery_state.json")
    try:
        controller.save(path)
        restored = RecoveryController.load(path)
        assert restored.admit(1_800_000_000, 2_100_000_000) is Admission.DEFER
        assert restored.learned_pagefile_floor_bytes == 2_256_000_000
    finally:
        if path.exists():
            path.unlink()


def test_learning_margin_configuration_survives_process_restart(tmp_path):
    controller = RecoveryController(learning_margin_bytes=128_000_000)
    path = tmp_path / "recovery.json"
    controller.save(path)
    restored = RecoveryController.load(path)
    assert restored.learning_margin_bytes == 128_000_000
