from aggregate_results import classify


def test_classify_keeps_resource_deferral_distinct_from_failure():
    assert classify({"passed": False, "actions": ["resource_gate_block"]}) == "resource_deferred"
    assert classify({"passed": False, "actions": ["model_error"]}) == "model_error"


def test_classify_requires_verifier_pass_for_success():
    assert classify({"passed": True, "actions": ["pytest_pass"]}) == "verified_pass"
    assert classify({"passed": False, "actions": ["pytest_fail"]}) == "verified_fail_or_incomplete"
