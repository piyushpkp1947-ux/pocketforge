from safe_coding_session import should_repair


def test_session_repairs_verified_failures():
    assert should_repair({"passed": False, "actions": ["pytest_fail"]})
    assert should_repair({"passed": False, "actions": ["syntax_error"]})


def test_session_does_not_repair_resource_or_model_failures():
    assert not should_repair({"passed": False, "actions": ["resource_gate_block"]})
    assert not should_repair({"passed": False, "actions": ["model_error"]})
    assert not should_repair({"passed": True, "actions": ["pytest_pass"]})
