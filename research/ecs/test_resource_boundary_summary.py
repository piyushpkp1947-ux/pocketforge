from resource_boundary_summary import summarize


def test_summary_ignores_missing_records(tmp_path):
    rows = summarize([tmp_path / "missing.json"])
    assert rows == []
