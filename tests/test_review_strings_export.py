"""tools/review_strings_export.py: Pruefbogen aus .strings-Dateien."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import review_strings_export as rse  # noqa: E402


def test_parse_skips_comments_and_unescapes():
    t = '/* x */\n"Say \\"hi\\"" = "こんにちは";\n"=a" = "b";\n'
    assert rse.parse_strings(t) == [('Say "hi"', "こんにちは"), ("=a", "b")]


def test_render_protects_formulas():
    out = rse.render([("=a", "b")])
    assert out.splitlines()[0].startswith("key,")
    assert "'=a" in out


def test_main_missing_language(tmp_path, capsys):
    assert rse.main(["xx", "--dir", str(tmp_path)]) == 1


def test_main_writes_file(tmp_path):
    d = tmp_path / "ja.lproj"
    d.mkdir()
    (d / "Localizable.strings").write_text('"A" = "B";\n', encoding="utf-8")
    out = tmp_path / "o.csv"
    assert rse.main(["ja", "--dir", str(tmp_path), "--out", str(out)]) == 0
    assert "A" in out.read_text(encoding="utf-8-sig")
