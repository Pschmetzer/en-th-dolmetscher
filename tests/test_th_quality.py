"""tools/th_quality.py: misst nur, was sich messen lässt, und schlägt bei einer harten Regelverletzung an."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import th_quality as Q  # noqa: E402


def pack(*phrases):
    return ("x.json", {"id": "x", "phrases": [dict(th=t, **kw) for t, kw in phrases]})


def test_clean_pack_has_no_violations():
    m = Q.measure([pack(("ขอน้ำหน่อย", {}), ("ช่วยด้วย", {"critical": True, "rom": "chuai duai"}))])
    assert not any(m["regelverstoesse"].values())
    assert m["saetze"] == 2 and m["kritisch"] == 1 and m["lautschrift_prozent"] == 50.0


def test_each_hard_rule_is_found():
    m = Q.measure([pack(("ขอน้ำครับ", {}), ("ฉันหิว", {}), ("ขอน้ำนะ", {}), ("ช่วยด้วย", {}), ("ช่วยด้วย", {}), ("water", {}))])
    v = m["regelverstoesse"]
    assert v["partikel"] == ["x[0]"] and v["pronomen"] == ["x[1]"] and v["vertrautes_na"] == ["x[2]"]
    assert v["dublette"] == ["x[4]"] and v["ohne_thai_schrift"] == ["x[5]"]


def test_review_status_and_bench_cases_are_counted():
    index = {"packs": [{"id": "x", "reviewed": True}, {"id": "y", "reviewed": False}]}
    cases = [{"lang": "th", "tags": ["num"]}, {"lang": "th", "tags": ["num", "time"]}, {"lang": "en", "tags": ["num"]}]
    m = Q.measure([pack(("ขอน้ำหน่อย", {}))], index, cases)
    assert m["pakete_muttersprachlich_geprueft"] == 1 and m["benchmark_thai_faelle"] == 2
    assert m["benchmark_tags"] == {"num": 2, "time": 1}


def test_repository_packs_pass_the_check(capsys):
    assert Q.main(["--check", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["pakete"] >= 253
