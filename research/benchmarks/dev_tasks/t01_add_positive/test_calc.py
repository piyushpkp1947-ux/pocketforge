import pytest
from calc import add_positive


def test_adds_positive_values():
    assert add_positive(2, 3) == 5


@pytest.mark.parametrize("a,b", [(-1, 2), (2, -1), (-1, -1)])
def test_rejects_any_non_positive_value(a, b):
    with pytest.raises(ValueError):
        add_positive(a, b)
