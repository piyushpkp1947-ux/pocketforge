from pricing import final_price


def test_discount_is_subtracted_from_original_price():
    assert final_price(100, 20) == 80.00
    assert final_price(49.99, 10) == 44.99


def test_zero_discount():
    assert final_price(25, 0) == 25
