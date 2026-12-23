"""Aufnahmebogen fuer echte Stimmen (bench/recording_sheet.py)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bench"))
import recording_sheet as rs  # noqa: E402

CASES = [
    {"id": "th01", "lang": "th", "text": "ฉันง่วงนอนครับ", "tags": ["short"]},
    {"id": "en01", "lang": "en", "text": "Where is the station?", "tags": ["phone"]},
]


def test_rows_mark_recorded_and_missing(tmp_path):
    (tmp_path / "th01.WAV").write_bytes(b"x")
    rows = rs.build_rows(CASES, tmp_path)
    assert [(r["id"], r["recorded"]) for r in rows] == [("th01", True), ("en01", False)]
    assert [r["id"] for r in rs.build_rows(CASES, tmp_path, missing_only=True)] == ["en01"]


def test_all_runner_extensions_count_as_recorded(tmp_path):
    (tmp_path / "th01.aiff").write_bytes(b"x")
    (tmp_path / "en01.ogg").write_bytes(b"x")
    assert rs.build_rows(CASES, tmp_path, missing_only=True) == []
    (tmp_path / "x.caf").write_bytes(b"x")
    assert "x" in rs.recorded_ids(tmp_path)


def test_filters_by_lang_and_tag(tmp_path):
    assert [r["id"] for r in rs.build_rows(CASES, tmp_path, lang="en")] == ["en01"]
    assert [r["id"] for r in rs.build_rows(CASES, tmp_path, tags=["short"])] == ["th01"]


def test_missing_dir_and_render(tmp_path):
    rows = rs.build_rows(CASES, tmp_path / "nope")
    assert "Aufgenommen: 0 von 2" in rs.render(rows, "text")
    assert json.loads(rs.render(rows, "json"))[0]["id"] == "th01"


def test_real_cases_file_loads():
    assert len(rs.load_cases()) >= 40
