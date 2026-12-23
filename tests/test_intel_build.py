"""Intel-Macs (Roadmap): build.sh und setup-env.sh kennen x86_64. Nur Quelltext-Prüfungen, laufen ohne macOS."""
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = (ROOT / "build.sh").read_text(encoding="utf-8")
SETUP = (ROOT / "build-support" / "setup-env.sh").read_text(encoding="utf-8")


def test_build_architektur_aus_umgebung_und_nur_zwei_werte():
    assert 'ARCH="${DOLMETSCHER_ARCH:-$(uname -m)}"' in BUILD
    assert re.search(r"arm64\|x86_64\) ;;", BUILD)
    assert "exit 1" in BUILD.split('case "$ARCH" in', 1)[1].split("esac", 1)[0]


def test_build_hat_kein_festes_arm64_mehr_im_ziel():
    code = "\n".join(l for l in BUILD.splitlines() if not l.lstrip().startswith("#"))
    assert "arm64-apple-macos" not in code
    assert '-target "$ARCH-apple-macos$MIN_MACOS"' in BUILD
    assert "<array><string>$ARCH</string></array>" in BUILD


def test_build_stempel_im_bundle_traegt_die_zielarchitektur():
    assert 'make-stamp.sh requirements.txt "${DOLMETSCHER_STAMP_PYTHON:-3.12}" "$ARCH" > "$NEWAPP/Contents/Resources/env-stamp"' in BUILD


def test_build_querbau_ohne_passendes_uv():
    assert 'lipo -archs "$UV_BIN"' in BUILD
    blk = BUILD.split('lipo -archs "$UV_BIN"', 1)[1].split("\nfi\n", 1)[0]
    assert 'RELEASE" = 1' in blk and 'UV_BIN=""' in blk


def test_setup_env_laesst_x86_64_zu():
    line = next(l for l in SETUP.splitlines() if 'uname -m' in l and "fail arch" in l)
    assert "arm64|x86_64" in line


def test_stempel_mit_x86_64():
    out = subprocess.run(["bash", str(ROOT / "build-support" / "make-stamp.sh"), str(ROOT / "requirements.txt"),
                          "3.12", "x86_64"], capture_output=True, text=True).stdout
    assert out.endswith("arch=x86_64\n")


def test_bash_syntax():
    for f in (ROOT / "build.sh", ROOT / "build-support" / "setup-env.sh"):
        assert subprocess.run(["bash", "-n", str(f)]).returncode == 0
