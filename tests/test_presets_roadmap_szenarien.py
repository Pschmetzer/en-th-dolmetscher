"""Zwei weitere Szenarien: Supermarkt, Toilette und Hygiene unterwegs."""
import json
import pathlib
import re

import pytest

import presets as P

ROOT = pathlib.Path(__file__).resolve().parent.parent
IDS = ["supermarket-grocery", "public-toilet-hygiene"]
ALL = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (ROOT / "presets").glob("*.json")}


@pytest.mark.parametrize("pid", IDS)
def test_pack_valid_and_sized(pid):
    d = ALL[pid]
    assert P.validate(d) == [] and d["id"] == pid
    assert 16 <= len(d["phrases"]) <= 20
    assert len(d["glossary"]) == 6
    assert d["style"] == "polite"
    assert "maschinell" in d["note"]["de"] and "machine-made" in d["note"]["en"]


@pytest.mark.parametrize("pid", IDS)
def test_critical_first_and_present(pid):
    flags = [bool(p.get("critical")) for p in ALL[pid]["phrases"]]
    assert flags == sorted(flags, reverse=True) and sum(flags) >= 3


@pytest.mark.parametrize("pid", IDS)
def test_thai_neutral(pid):
    for p in ALL[pid]["phrases"]:
        th = p["th"]
        assert "ครับ" not in th and "ค่ะ" not in th and "ฉัน" not in th and not th.startswith("ผม")
        assert not re.search(r"นะ(\s|$)", th)


def test_web_lists_and_docs():
    for name in ("index.html", "sw.js"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for pid in IDS:
            assert "'%s'" % pid in text
    docs = (ROOT / "docs" / "PRESETS.md").read_text(encoding="utf-8")
    for pid in IDS:
        assert "`%s`" % pid in docs
