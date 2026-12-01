from text_utils import slugify


def test_slugifies_spaces_and_punctuation():
    assert slugify(" Hello, World! ") == "hello-world"


def test_collapses_repeated_separators():
    assert slugify("a---b") == "a-b"
