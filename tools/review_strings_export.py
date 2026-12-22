#!/usr/bin/env python3
"""Pruefbogen fuer die Oberflaechentexte einer Sprache aus ios/Dolmetscher/<sprache>.lproj/Localizable.strings.

Aufruf:  python3 tools/review_strings_export.py LANG [--dir ios/Dolmetscher] [--out DATEI]
Erfasst nur die .strings-Dateien. Die meisten Texte der iPhone-App stehen in `L10n*.swift` und der Mac-App in
`app/L10n.swift`; die sind hier NICHT enthalten (siehe docs/MUTTERSPRACHLER.md). Nur Standardbibliothek.
Spalten: key (englischer Text), Uebersetzung, Status (ok/korrigiert/unklar), Korrektur, Kommentar.
"""
import argparse
import csv
import io
import pathlib
import re
import sys

LINE = re.compile(r'^\s*"((?:[^"\\]|\\.)*)"\s*=\s*"((?:[^"\\]|\\.)*)"\s*;\s*$')
FORMULA = ("=", "+", "-", "@", "\t", "\r")
COLUMNS = ["key", "Uebersetzung", "Status", "Korrektur", "Kommentar"]


def parse_strings(text):
    out = []
    for line in text.splitlines():
        m = LINE.match(line)
        if m:
            out.append((m.group(1).replace('\\"', '"'), m.group(2).replace('\\"', '"')))
    return out


def protect(v):
    return "'" + v if v.startswith(FORMULA) else v


def render(pairs):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(COLUMNS)
    for k, v in pairs:
        w.writerow([protect(k), protect(v), "", "", ""])
    return buf.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("lang", help="z. B. ja, ko, zh-Hans, vi, id, es, fr")
    ap.add_argument("--dir", default="ios/Dolmetscher")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    f = pathlib.Path(a.dir) / (a.lang + ".lproj") / "Localizable.strings"
    if not f.is_file():
        print("Keine Datei: %s" % f, file=sys.stderr)
        return 1
    text = render(parse_strings(f.read_text(encoding="utf-8")))
    if a.out:
        pathlib.Path(a.out).write_text(text, encoding="utf-8-sig", newline="")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
