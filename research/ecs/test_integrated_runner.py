from integrated_runner import extract_source


def test_extract_source_preserves_implementation_imports_and_removes_filename():
    raw = "import re\n\ndef slugify(text):\n    return re.sub(r' +', '-', text)\n\ntext_utils.py\n"
    result = extract_source(raw, "text_utils.py")
    assert "import re" in result
    assert "text_utils.py" not in result


def test_extract_source_removes_echoed_tests():
    raw = "def add(a, b):\n    return a + b\n\nimport pytest\nfrom calc import add\n"
    result = extract_source(raw, "calc.py")
    assert "import pytest" not in result
    assert "def add" in result


def test_extract_source_stops_at_echoed_filename():
    raw = "def add(a, b):\n    return a + b\n\ncalc.py\n```python\ndef add(a, b):\n    return a + b\n```"
    result = extract_source(raw, "calc.py")
    assert "```" not in result
    assert result.count("def add") == 1


def test_extract_source_finds_fenced_code_after_prose():
    raw = "Here is the corrected file:\n\n```python\ndef add(a, b):\n    return a + b\n```"
    result = extract_source(raw, "calc.py")
    assert result.startswith("def add")
    compile(result, "calc.py", "exec")


def test_extract_source_removes_filename_heading():
    raw = "text_utils.py\n===========\n\ndef slugify(text):\n    return text.lower()\n"
    result = extract_source(raw, "text_utils.py")
    assert result.startswith("def slugify")
