import json
from pathlib import Path

import verifier_repair


def _task(tmp_path: Path) -> Path:
    task = tmp_path / "task"
    task.mkdir()
    (task / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    (task / "test_calc.py").write_text(
        "from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n", encoding="utf-8"
    )
    return task


def test_repair_retries_after_syntax_error_and_accepts_clean_candidate(tmp_path, monkeypatch):
    task = _task(tmp_path)
    initial = tmp_path / "initial.json"
    initial.write_text(json.dumps({"rawOutput": "def add(a, b):\n    return a - b\n"}), encoding="utf-8")
    responses = [
        ("def add(a, b):\n    return a +\n", "", 0),
        ("def add(a, b):\n    return a + b\n", "", 0),
    ]
    monkeypatch.setattr(verifier_repair, "call_ollama_http", lambda *args, **kwargs: responses.pop(0))
    result = verifier_repair.repair(task, initial, tmp_path / "out.json", max_attempts=2)
    assert result["afterPass"] is True
    assert len(result["attempts"]) == 2
    assert result["attempts"][0]["validationError"] == "syntax_error"


def test_repair_zero_attempts_only_reports_baseline(tmp_path):
    task = _task(tmp_path)
    initial = tmp_path / "initial.json"
    initial.write_text(json.dumps({"rawOutput": "def add(a, b):\n    return a - b\n"}), encoding="utf-8")
    result = verifier_repair.repair(task, initial, tmp_path / "out.json", max_attempts=0)
    assert result["afterPass"] is False
    assert result["attempts"] == []


def test_summarize_verifier_log_keeps_actionable_assertion_lines():
    log = """
    FAILED test_items.py::test_preserves_order - assert [3, 1, 3] == [3, 1]
    E       AssertionError: assert [3, 1, 3] == [3, 1]
    irrelevant traceback frame
    """
    summary = verifier_repair.summarize_verifier_log(log)
    assert "FAILED test_items.py::test_preserves_order" in summary
    assert "AssertionError" in summary
    assert "irrelevant traceback frame" not in summary


def test_summarize_test_contract_translates_assertions():
    contract = verifier_repair.summarize_test_contract(
        'assert slugify("a---b") == "a-b"\nassert x > 0\n'
    )
    assert 'slugify("a---b") must return "a-b"' in contract
    assert "assert x > 0" not in contract


def test_failure_signature_is_stable_for_repeated_assertions():
    first = "FAILED test_x.py::test_one - assert 1 == 2\nE       AssertionError: assert 1 == 2\n"
    second = "FAILED test_x.py::test_one - assert 7 == 9\nE       AssertionError: assert 7 == 9\n"
    assert verifier_repair.failure_signature(first) == verifier_repair.failure_signature(second)


def test_classify_failure_distinguishes_interface_and_semantics():
    assert verifier_repair.classify_failure("ImportError: cannot import name 'x'") == "format_or_interface"
    assert verifier_repair.classify_failure("FAILED test_x.py::test_one - assert 1 == 2") == "semantic_behavior"


def test_test_contamination_guard_rejects_embedded_tests():
    assert verifier_repair.has_test_contamination("def test_wrong():\n    pass\n")
    assert verifier_repair.has_test_contamination("assert helper(1) == 1\n")
    assert not verifier_repair.has_test_contamination("def helper():\n    return 1\n")
    assert verifier_repair.classify_failure("test_contamination: test_ function") == "format_or_interface"


def test_select_source_file_follows_test_import_over_candidate(tmp_path):
    task = tmp_path / "task"
    task.mkdir()
    (task / "calc_candidate.py").write_text("def add_positive(a, b): return a + b\n")
    (task / "calc.py").write_text("def add_positive(a, b): return a + b\n")
    test_file = task / "test_calc.py"
    test_file.write_text("from calc import add_positive\n")
    assert verifier_repair.select_source_file(task, test_file).name == "calc.py"


def test_repair_admission_defers_under_low_headroom(tmp_path, monkeypatch):
    task = _task(tmp_path)
    initial = tmp_path / "initial.json"
    initial.write_text(json.dumps({"rawOutput": "def add(a, b):\n    return a - b\n"}), encoding="utf-8")
    monkeypatch.setattr(verifier_repair, "memory_headroom", lambda: {
        "availablePhysicalBytes": 100,
        "availablePagefileBytes": 100,
    })
    result = verifier_repair.repair(
        task, initial, tmp_path / "out.json", max_attempts=1,
        min_headroom_bytes=1_000,
    )
    assert result["resourceDeferred"] is True
    assert result["attempts"][0]["resourceDeferred"] is True
