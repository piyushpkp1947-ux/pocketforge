from allocation_probe import probe_virtual_allocation


def test_probe_rejects_non_positive_size():
    result = probe_virtual_allocation(0)
    assert not result.succeeded
    assert "positive" in result.error


def test_probe_has_structured_result_for_small_request():
    result = probe_virtual_allocation(1_048_576)
    assert result.requested_bytes == 1_048_576
    # Windows should perform the real probe; other platforms report explicit
    # unsupported rather than pretending the allocation was tested.
    assert result.succeeded or result.error
