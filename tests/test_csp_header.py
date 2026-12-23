"""_headers: die CSP als Header ist dieselbe wie das Meta-Tag in index.html (plus frame-ancestors); Smoke-Prüfung des Headers."""
import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("pages_smoke", ROOT / "tools" / "pages_smoke.py")
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def _meta():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    return re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)


def test_headers_file_matches_meta_csp():
    text = (ROOT / "_headers").read_text(encoding="utf-8")
    line = next(ln for ln in text.splitlines() if ln.strip().startswith("Content-Security-Policy:"))
    value = line.split(":", 1)[1].strip()
    assert value == _meta() + "; frame-ancestors 'none'"
    assert "X-Content-Type-Options: nosniff" in text


def test_header_errors():
    assert smoke.header_errors({})
    assert smoke.header_errors({"content-security-policy": "script-src 'self'"})
    assert smoke.header_errors({"content-security-policy": "default-src 'none'; img-src 'self'"}) == []
