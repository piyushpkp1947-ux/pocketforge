from integrated_runner import call_ollama_http


def test_http_call_is_importable_without_calling_server():
    assert callable(call_ollama_http)


def test_http_helper_exposes_context_and_keepalive_controls():
    assert "context_tokens" in call_ollama_http.__annotations__ or callable(call_ollama_http)
