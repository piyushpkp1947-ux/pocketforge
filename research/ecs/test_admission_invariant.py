import json

from integrated_runner import run_task


def test_rejected_envelope_never_calls_model(tmp_path, monkeypatch):
    task = tmp_path / "task"
    task.mkdir()
    (task / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    (task / "test_calc.py").write_text(
        "from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n", encoding="utf-8"
    )
    envelope = tmp_path / "envelope.json"
    envelope.write_text(json.dumps({
        "margin_bytes": 128_000_000,
        "observations": {
            "qwen3:1.7b|512": [{
                "physical": 40_000_000_000,
                "pagefile": 40_000_000_000,
                "succeeded": False,
            }]
        },
    }), encoding="utf-8")
    calls = []

    def forbidden_call(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called after envelope rejection")

    monkeypatch.setattr("integrated_runner.call_ollama_http", forbidden_call)
    result = run_task(
        task, "qwen3:1.7b", tmp_path / "result.json",
        context_tokens=512, context_ladder=[512], envelope_state_path=envelope,
    )
    assert "resource_gate_block" in result["actions"]
    assert calls == []
