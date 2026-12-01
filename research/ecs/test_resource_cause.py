from resource_cause import classify_limiting_resource


def test_classifies_lower_normalized_headroom():
    resource, confidence = classify_limiting_resource(500, 1500, physical_floor=1000, pagefile_floor=1000)
    assert resource == "physical"
    assert confidence > 0


def test_classifies_balanced_headroom():
    resource, confidence = classify_limiting_resource(1000, 1050)
    assert resource == "balanced"
    assert confidence < 0.10


def test_invalid_measurements_are_unknown():
    assert classify_limiting_resource(-1, 100)[0] == "unknown"
