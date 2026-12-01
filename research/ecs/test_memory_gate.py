from integrated_runner import memory_headroom


def test_memory_headroom_returns_named_fields():
    result = memory_headroom()
    assert set(result) == {"availablePhysicalBytes", "availablePagefileBytes"}
