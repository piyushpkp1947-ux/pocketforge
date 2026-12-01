import pytest
from stats import average


def test_average_numbers():
    assert average([2, 4, 6]) == 4


def test_empty_sequence_has_clear_error():
    with pytest.raises(ValueError):
        average([])
