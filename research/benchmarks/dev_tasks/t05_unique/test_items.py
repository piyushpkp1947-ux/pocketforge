from items import unique_in_order


def test_preserves_order():
    assert unique_in_order([3, 1, 3, 2, 1]) == [3, 1, 2]
