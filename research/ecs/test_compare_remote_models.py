import json

from compare_remote_models import load_records


def test_one_session_is_not_counted_as_four_records(tmp_path):
    root = tmp_path / "session"
    root.mkdir()
    for name, value in {
        "envelope.json": {"observations": {}},
        "initial.json": {"passed": True},
        "recovery.json": {"failures": 0},
        "session.json": {"passed": True},
    }.items():
        (root / name).write_text(json.dumps(value), encoding="utf-8")
    records = load_records(tmp_path)
    assert len(records) == 1
    assert records[0]["passed"] is True
