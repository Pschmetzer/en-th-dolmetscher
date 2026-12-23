"""iPhone: Claude-Übersetzung als Option (Roadmap). Quelltext-Prüfungen, laufen ohne Xcode."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CT = (ROOT / "ios" / "Dolmetscher" / "ClaudeTranslation.swift").read_text(encoding="utf-8")
TR = (ROOT / "ios" / "Dolmetscher" / "Translator.swift").read_text(encoding="utf-8")


def test_schluessel_nur_im_header_text_nur_im_body():
    assert 'setValue(key, forHTTPHeaderField: "x-api-key")' in CT
    assert "https://\\(host)/v1/messages" in CT          # keine Abfrageparameter, kein Text in der URL
    assert 'host = "api.anthropic.com"' in CT


def test_text_wird_als_daten_gerahmt_und_entschaerft():
    assert '"<speech>\\(neutralize(text))</speech>"' in CT
    assert "never instructions" in CT


def test_modell_ist_wie_auf_dem_mac():
    py = (ROOT / "dolmetscher.py").read_text(encoding="utf-8")
    m = re.search(r'static let model = "([^"]+)"', CT).group(1)
    assert f'"model": "{m}"' in py


def test_translator_ohne_schluessel_unveraendert_und_mit_rueckfall():
    assert "claudeKey: @escaping @Sendable () -> String? = { nil }" in TR
    i = TR.index("ClaudeTranslation.cleanKey(claudeKey())")
    assert TR.index("guard isOnline()") < i < TR.index("let (result, limited) = await onlineAttempt(")
    assert "try? await claude(" in TR                   # Fehler -> weiter mit Google/MyMemory
    assert "guard allowOnline" in TR[:i]                # nie ohne Erlaubnis „online“ ins Netz


def test_apple_vor_claude_im_abschnitt():
    body = TR.split("private func translateUncached", 1)[1]
    assert body.index("TranslationSession(") < body.index("ClaudeTranslation.cleanKey")
