#!/usr/bin/env python3
"""Ist ein Mac-Release faellig? Faellig: unter "Unreleased" steht etwas und der letzte Release ist mindestens
--days Tage alt. Gibt dann den Text fuer die Erinnerung (Issue) aus, sonst nichts. Exitcode 0 in beiden Faellen,
1 wenn CHANGELOG.md keinen datierten Release hat.

Aufruf:  python3 tools/release_due.py [--days 28] [--today 2027-01-31]
"""
import argparse
import datetime
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import changelog_extract  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
HEADING_RE = re.compile(r"^([\d.]+) \((\d{1,2}) (\w+) (\d{4})\)$")


def last_release(text):
    """(Version, Datum) des obersten datierten Abschnitts oder None."""
    for name, _ in changelog_extract.sections(text):
        m = HEADING_RE.match(name)
        if m and m.group(3) in MONTHS:
            return m.group(1), datetime.date(int(m.group(4)), MONTHS.index(m.group(3)) + 1, int(m.group(2)))
    return None


def reminder(text, today, days):
    """Erinnerungstext oder "" (nichts faellig). ValueError ohne datierten Release."""
    last = last_release(text)
    if last is None:
        raise ValueError("kein Abschnitt '## X.Y (Tag Monat Jahr)' in CHANGELOG.md")
    version, date = last
    age = (today - date).days
    entries = (changelog_extract.extract(text, "Unreleased") or "").strip()
    if not entries or age < days:
        return ""
    count = sum(1 for line in entries.splitlines() if line.startswith("- "))
    return (f"Der letzte Release {version} ist {age} Tage alt, unter *Unreleased* stehen {count} Einträge.\n\n"
            "Schritte: `docs/RELEASE.md` (Version anheben, Changelog umbenennen, Tag setzen, "
            "`python3 tools/release_signed.py`, Entwurf veröffentlichen).")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=28)
    ap.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date.today())
    ap.add_argument("--file", default=str(ROOT / "CHANGELOG.md"))
    args = ap.parse_args(argv)
    try:
        body = reminder(pathlib.Path(args.file).read_text(encoding="utf-8"), args.today, args.days)
    except ValueError as e:
        print(f"Fehler: {e}", file=sys.stderr)
        return 1
    if body:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
