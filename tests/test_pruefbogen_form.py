"""Formular fuer Muttersprachler (pruefbogen.html): gleiches CSV wie tools/review_export.py, der Import nimmt es an."""
import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = (ROOT / "pruefbogen.html").read_text(encoding="utf-8")
SCRIPT = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node fehlt")
sys.path.insert(0, str(ROOT / "tools"))


def node(expr):
    body = SCRIPT.replace("'use strict';", "")
    code = "var document;" + body + "\nprocess.stdout.write(JSON.stringify(" + expr + "));"
    r = subprocess.run(["node", "-"], input=code, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_page_is_self_contained_and_accessible():
    assert "form-action 'none'" in HTML and "default-src 'none'" in HTML
    assert 'name="robots" content="noindex"' in HTML
    assert not re.search(r"https?://(?!www\.w3\.org)", HTML.replace("docs/MUTTERSPRACHLER.md", ""))
    assert 'lang="th"' in HTML or "lang = 'th'" in HTML
    assert "aria-live" in HTML and "focus-visible" in HTML and "prefers-color-scheme" in HTML


@needs_node
def test_csv_matches_review_export_for_untouched_pack():
    import review_export as rx
    packs = [json.loads((ROOT / "presets" / "doctor.json").read_text(encoding="utf-8"))]
    expected = rx.render_csv(rx.build_rows([("doctor.json", packs[0])]))
    got = node("buildCsv(packRows(%s, false).map(r => ({id: r.id, en: r.en, th: r.th})))" % json.dumps(packs[0]))
    assert got == expected


@needs_node
def test_answers_and_formula_protection():
    out = node("buildCsv([{id:'a:01',en:'=x, \"q\"',th:'ก',status:'korrigiert',fix:' ข ',comment:'+c'},"
               "{id:'a:02',en:'b',th:'ค',status:'korrigiert',fix:''},{id:'a:03',en:'c',th:'ง',status:'bogus'}])")
    lines = out.lstrip("\ufeff").split("\r\n")
    assert lines[1] == "a:01,\"'=x, \"\"q\"\"\",,ก,korrigiert,ข,'+c"
    assert lines[2] == "a:02,b,,ค,,,"          # korrigiert ohne Fassung -> offen
    assert lines[3] == "a:03,c,,ง,,,"


@needs_node
def test_critical_first_and_ids_follow_file_position():
    pack = {"id": "p", "phrases": [{"en": "a", "th": "1"}, {"en": "b", "th": "2", "critical": True}]}
    assert [r["id"] for r in node("packRows(%s, false)" % json.dumps(pack))] == ["p:02", "p:01"]
    assert [r["id"] for r in node("packRows(%s, true)" % json.dumps(pack))] == ["p:02"]


@needs_node
def test_filled_sheet_is_accepted_by_import(tmp_path):
    import review_import as ri
    pack = json.loads((ROOT / "presets" / "doctor.json").read_text(encoding="utf-8"))
    rows = [{"id": "doctor:%02d" % (i + 1), "en": p["en"], "th": p["th"], "status": "ok" if i else "unklar",
             "comment": "test"} for i, p in enumerate(pack["phrases"])]
    f = tmp_path / "b.csv"
    f.write_bytes(node("buildCsv(%s)" % json.dumps(rows)).encode("utf-8"))
    cmd = [sys.executable, str(ROOT / "tools" / "review_import.py"), str(f)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert ri is not None
