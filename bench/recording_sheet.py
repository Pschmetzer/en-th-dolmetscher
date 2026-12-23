#!/usr/bin/env python3
"""Aufnahmebogen fuer echte Stimmen: was vorgelesen werden soll und was in bench/audio/real/ noch fehlt.

Aufruf:  python3 bench/recording_sheet.py [--lang th|en|all] [--tags TAG,...] [--format text|md|json] [--missing]
Quelle ist bench/cases.json; die Referenztexte werden woertlich vorgelesen. Aufnahmen heissen <id>.wav (auch .m4a,
.mp3, .flac) und liegen in bench/audio/real/. run_bench.py nimmt sie bevorzugt. Nur Standardbibliothek, kein Netz.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIO_EXT = (".wav", ".m4a", ".mp3", ".aiff", ".flac", ".ogg", ".caf")   # wie run_bench.py


def load_cases(path=None):
    return json.loads((path or HERE / "cases.json").read_text(encoding="utf-8"))


def recorded_ids(audio_dir):
    d = Path(audio_dir)
    if not d.is_dir():
        return set()
    return {p.stem for p in d.iterdir() if p.suffix.lower() in AUDIO_EXT}


def build_rows(cases, audio_dir, lang="all", tags=None, missing_only=False):
    have = recorded_ids(audio_dir)
    want = {t for t in (tags or []) if t}
    rows = []
    for c in cases:
        if lang != "all" and c.get("lang") != lang:
            continue
        if want and not want & set(c.get("tags", [])):
            continue
        done = c["id"] in have
        if missing_only and done:
            continue
        rows.append({"id": c["id"], "lang": c.get("lang", ""), "text": c.get("text", ""),
                     "tags": c.get("tags", []), "recorded": done})
    return rows


def render(rows, fmt):
    if fmt == "json":
        return json.dumps(rows, ensure_ascii=False, indent=2)
    total = len(rows)
    done = sum(r["recorded"] for r in rows)
    lines = []
    if fmt == "md":
        lines += ["| Datei | Sprache | Text | Stand |", "|---|---|---|---|"]
        lines += ["| `%s.wav` | %s | %s | %s |" % (r["id"], r["lang"], r["text"].replace("|", "\\|"),
                                                  "ja" if r["recorded"] else "offen") for r in rows]
    else:
        lines += ["%s  [%s]  %s  (%s)" % (r["id"], r["lang"], r["text"], "ja" if r["recorded"] else "offen")
                  for r in rows]
    lines.append("")
    lines.append("Aufgenommen: %d von %d" % (done, total))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lang", choices=("th", "en", "all"), default="all")
    ap.add_argument("--tags", default="", help="nur Faelle mit einem dieser Tags (Komma)")
    ap.add_argument("--format", choices=("text", "md", "json"), default="text")
    ap.add_argument("--missing", action="store_true", help="nur Faelle ohne Aufnahme")
    ap.add_argument("--audio-dir", default=str(HERE / "audio" / "real"))
    a = ap.parse_args(argv)
    rows = build_rows(load_cases(), a.audio_dir, a.lang, [t.strip() for t in a.tags.split(",")], a.missing)
    print(render(rows, a.format))
    return 0


if __name__ == "__main__":
    sys.exit(main())
