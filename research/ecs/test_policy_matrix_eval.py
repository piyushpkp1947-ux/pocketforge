from policy_matrix_eval import classify_outcome, summarize


def test_classify_controller_outcomes():
    assert classify_outcome({"passed": True}) == "verified_success"
    assert classify_outcome({"actions": ["resource_gate_block"]}) == "safe_defer"
    assert classify_outcome({"actions": ["context_envelope_fallback_512"]}) == "fallback_attempt"
    assert classify_outcome({"stagnationDetected": True}) == "semantic_stagnation"


def test_summarize_reports_safe_decision_rate():
    result = summarize([{"passed": True}, {"resourceDeferred": True}, {"actions": ["pytest_fail"]}])
    assert result["total"] == 3
    assert result["counts"]["verified_success"] == 1
    assert result["safe_decision_rate"] == 0.6667
