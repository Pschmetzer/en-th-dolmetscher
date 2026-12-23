#!/usr/bin/env python3
"""Thai-Qualitaet auf einer Seite: die messbaren Zahlen, getrennt von dem, was nur Menschen beurteilen.

Aufruf:  python3 tools/th_quality.py [--dir ORDNER] [--json] [--check]
Gemessen wird nur, was sich automatisch pruefen laesst (Regeln aus docs/PRESETS.md, Schrift, Lautschrift, Pruefstand
der Pakete, Thai-Faelle im Benchmark). Es sagt nichts ueber Natuerlichkeit oder Hoeflichkeit; dafuer bleibt der
Pruefstand der Muttersprachler (`reviewed`). Mit --check endet es mit Exitcode 1, wenn eine harte Regel verletzt ist
(Hoeflichkeitspartikel, Pronomen, vertrautes naa, Dubletten, Satz ohne Thai-Schrift). Ausgabe deterministisch."""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _presetlib import is_thai_char, load_packs, norm  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTICLE = re.compile("ครับ|ค่ะ|คะ")
FAMILIAR_NA = re.compile(r"นะ(\s|$)")


def pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


def thai_ratio(text):
    letters = [c for c in text if c.isalpha()]
    return sum(1 for c in letters if is_thai_char(c)) / len(letters) if letters else 0.0


def measure(packs, index=None, cases=None):
    rules = {"partikel": [], "pronomen": [], "vertrautes_na": [], "dublette": [], "ohne_thai_schrift": []}
    n = crit = rom = 0
    for name, d in packs:
        pid = d.get("id", name[:-5])
        seen = set()
        for i, p in enumerate(d.get("phrases", [])):
            if not isinstance(p, dict):
                continue
            th = p.get("th", "")
            loc = "%s[%d]" % (pid, i)
            n += 1
            crit += bool(p.get("critical"))
            rom += bool(p.get("rom"))
            if PARTICLE.search(th):
                rules["partikel"].append(loc)
            if "ฉัน" in th or th.startswith("ผม"):
                rules["pronomen"].append(loc)
            if FAMILIAR_NA.search(th):
                rules["vertrautes_na"].append(loc)
            if norm(th) in seen:
                rules["dublette"].append(loc)
            seen.add(norm(th))
            if thai_ratio(th) < 0.5:
                rules["ohne_thai_schrift"].append(loc)
    flags = {p.get("id"): bool(p.get("reviewed")) for p in (index or {}).get("packs", []) if isinstance(p, dict)}
    reviewed = sum(1 for name, d in packs if flags.get(d.get("id", name[:-5]), False))
    th_cases = [c for c in (cases or []) if isinstance(c, dict) and c.get("lang") == "th"]
    tags = {}
    for c in th_cases:
        for t in c.get("tags", []):
            tags[t] = tags.get(t, 0) + 1
    return {
        "pakete": len(packs), "saetze": n, "kritisch": crit,
        "regelverstoesse": {k: v for k, v in rules.items()},
        "lautschrift_prozent": pct(rom, n),
        "pakete_muttersprachlich_geprueft": reviewed, "pakete_geprueft_prozent": pct(reviewed, len(packs)),
        "benchmark_thai_faelle": len(th_cases), "benchmark_tags": dict(sorted(tags.items())),
    }


def load_json(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def render(m):
    lines = ["Thai-Qualitaet (messbar)", "",
             "Pakete: %d, Saetze: %d, davon kritisch: %d" % (m["pakete"], m["saetze"], m["kritisch"]), "",
             "Harte Regeln (muss 0 sein):"]
    for k, v in m["regelverstoesse"].items():
        lines.append("  %-18s %d%s" % (k, len(v), "  " + ", ".join(v[:5]) if v else ""))
    lines += ["",
              "Lautschrift (rom) bei %.1f %% der Saetze (maschinell, oft falsch; nur Hilfe)" % m["lautschrift_prozent"],
              "Von Muttersprachlern geprueft: %d von %d Paketen (%.1f %%)" % (
                  m["pakete_muttersprachlich_geprueft"], m["pakete"], m["pakete_geprueft_prozent"]),
              "Benchmark: %d Thai-Faelle (synthetische Stimmen)" % m["benchmark_thai_faelle"],
              "", "Nicht gemessen: Natuerlichkeit, Hoeflichkeit, Kulturhinweise, Oberflaeche, echte Stimmen",
              "(siehe docs/TH-QUALITAET.md)."]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", default=str(ROOT / "presets"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    packs = load_packs(a.dir)
    index = load_json(ROOT / "presets-index.json")
    cases = load_json(ROOT / "bench" / "cases.json")
    m = measure(packs, index, cases if isinstance(cases, list) else (cases or {}).get("cases"))
    print(json.dumps(m, ensure_ascii=False, indent=2) if a.json else render(m))
    return 1 if a.check and any(m["regelverstoesse"].values()) else 0


if __name__ == "__main__":
    sys.exit(main())
