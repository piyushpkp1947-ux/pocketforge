import json

from integrated_runner import run_task


def test_each_rejected_model_context_pair_blocks_without_call(tmp_path, monkeypatch):
    task = tmp_path / "task"
    task.mkdir()
    (task / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    (task / "test_calc.py").write_text(
        "from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n", encoding="utf-8"
    )
    calls = []

    def forbidden_call(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("rejected pair must not call the model")

    monkeypatch.setattr("integrated_runner.call_ollama_http", forbidden_call)
    for model, context in (("qwen3:1.7b", 512), ("qwen3:1.7b", 4096),
                           ("qwen2.5-coder:1.5b", 512)):
        envelope = tmp_path / f"{model.replace(':', '_')}_{context}.json"
        envelope.write_text(json.dumps({
            "margin_bytes": 128_000_000,
            "observations": {
                f"{model}|{context}": [{
                    "physical": 40_000_000_000,
                    "pagefile": 40_000_000_000,
                    "succeeded": False,
                }]
            },
        }), encoding="utf-8")
        result = run_task(
            task, model, tmp_path / f"result_{context}.json",
            context_tokens=context, context_ladder=[context],
            envelope_state_path=envelope,
        )
        assert "resource_gate_block" in result["actions"]
    assert calls == []
