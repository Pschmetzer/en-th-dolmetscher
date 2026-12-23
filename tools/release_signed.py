#!/usr/bin/env python3
"""Haengt signierte, notarisierte Mac-Builds an den Release-ENTWURF eines Tags (docs/RELEASE.md).

Laeuft auf dem Mac der Maintainer: Zertifikat und Notarisierungsprofil bleiben in deren Schluesselbund, in der CI
gibt es keine Signatur-Secrets. Das Skript veroeffentlicht nichts; "Publish" bleibt ein Klick von Hand.

  export DOLMETSCHER_SIGN_IDENTITY="Developer ID Application: Name (TEAMID)"
  export DOLMETSCHER_NOTARY_PROFILE="name"      # xcrun notarytool store-credentials
  git checkout vX.Y && python3 tools/release_signed.py

Ablauf: Voraussetzungen pruefen (Variablen, Stand = Tag, nichts geaendert, Entwurf vorhanden) -> ./build.sh --release
-> ZIP, DMG und Pruefsummen hochladen -> unsignierte Dateien aus dem Entwurf entfernen.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REQUIRED_ENV = ("DOLMETSCHER_SIGN_IDENTITY", "DOLMETSCHER_NOTARY_PROFILE")


class Abort(Exception):
    pass


def run(cmd, env=None, capture=True):
    """Fuehrt cmd im Projektordner aus und liefert die Ausgabe; Abort bei Fehler."""
    r = subprocess.run(cmd, cwd=str(ROOT), env=env, text=True, capture_output=capture)
    if r.returncode != 0:
        raise Abort(f"{' '.join(cmd)} fehlgeschlagen ({r.returncode}) {(r.stderr or '').strip()}".rstrip())
    return (r.stdout or "").strip()


def project_version(root=ROOT):
    m = re.search(r'^version\s*=\s*"([^"]+)"', (root / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    if not m:
        raise Abort("Version in pyproject.toml nicht gefunden")
    return m.group(1)


def asset_names(version):
    """Was build.sh --release (mit Notarisierung) in build/ ablegt."""
    return [f"Dolmetscher-{version}{ext}" for ext in (".zip", ".zip.sha256", ".dmg", ".dmg.sha256")]


def release(env, root=ROOT, runner=run):
    missing = [k for k in REQUIRED_ENV if not env.get(k)]
    if missing:
        raise Abort("Es fehlt: " + ", ".join(missing))
    version = project_version(root)
    tag = f"v{version}"
    if runner(["git", "status", "--porcelain"]):
        raise Abort("Der Arbeitsordner hat Aenderungen: erst sauber auf den Tag wechseln.")
    if runner(["git", "rev-parse", "HEAD"]) != runner(["git", "rev-parse", f"{tag}^{{commit}}"]):
        raise Abort(f"HEAD ist nicht der Tag {tag}: git checkout {tag}")
    info = json.loads(runner(["gh", "release", "view", tag, "--json", "isDraft,assets"]))
    if not info["isDraft"]:
        raise Abort(f"Release {tag} ist schon veroeffentlicht und wird nicht veraendert.")

    build_env = dict(env)
    build_env.setdefault("DOLMETSCHER_SKIP_MODELS", "1")     # die Modelle liegen nicht im Bundle
    runner(["./build.sh", "--release"], env=build_env, capture=False)

    files = [root / "build" / n for n in asset_names(version)]
    absent = [f.name for f in files if not f.is_file()]
    if absent:
        raise Abort("Nach dem Bau fehlt: " + ", ".join(absent))
    runner(["gh", "release", "upload", tag, *[str(f) for f in files], "--clobber"])
    # Erst nach dem Hochladen: der Entwurf soll nie ohne Dateien dastehen.
    for asset in info["assets"]:
        if "-unsigned" in asset["name"]:
            runner(["gh", "release", "delete-asset", tag, asset["name"], "--yes"])
    return tag


def main():
    try:
        tag = release(os.environ)
    except Abort as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 1
    print(f"Signierte Dateien liegen im Entwurf {tag}. Notes lesen, dann von Hand auf 'Publish' klicken.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
