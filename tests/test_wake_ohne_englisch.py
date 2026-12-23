"""Wake-Word und Sprachbefehle auch ohne Englisch im Paar (Roadmap): das Weckwort bleibt Englisch, die Engine prüft
dann kurze, englisch klingende Äußerungen einmal auf Englisch."""
import collections
import types

import numpy as np
import pytest

import dolmetscher as d


@pytest.fixture(autouse=True)
def _pair():
    d.set_pair("de", "th")
    yield
    d.set_pair(*d.DEFAULT_PAIR)


@pytest.fixture
def ev(monkeypatch):
    events = []
    monkeypatch.setattr(d, "emit", lambda e, **kw: events.append((e, kw)))
    monkeypatch.setitem(d.LLM, "on", False)
    monkeypatch.setattr(d, "deliver_drain", lambda *a, **k: None)
    return events


def _engine(probs, en_text, calls):
    class Det:
        def detect_language(self, audio=None, language_detection_segments=2):
            return probs[0][0], probs[0][1], probs

    e = d.Engine.__new__(d.Engine)
    e.m_det, e.m, e.m_th, e.lock, e.paused, e.awake_until = Det(), None, None, "auto", False, 0.0
    e.spk, e.two_person = None, False
    e.translate_dir = {"de": True, "th": True}
    e.history, e.texts, e.last, e.mute = collections.deque(maxlen=8), {}, None, False
    e.polite, e.rate, e.volume, e.voices, e.earcons = "krub", 0, 1.0, {}, False
    e.recent = collections.OrderedDict()
    e._wake_wait = False
    said = []
    e.speaker = types.SimpleNamespace(add=lambda *a, **k: said.append(a))
    e.reply = lambda text: said.append(text)
    e.said = said

    def stt(audio, lang, hotwords=None, model=None, quick=False):
        calls.append((lang, hotwords))
        return (en_text if lang == "en" else "", -0.2, [types.SimpleNamespace(compression_ratio=1.1)])
    e._stt = stt
    return e


SHORT = np.full(int(d.SR * 1.5), 0.05, dtype=np.float32)
LONG = np.full(int(d.SR * 6), 0.05, dtype=np.float32)


def test_pause_ohne_englisch_im_paar(ev):
    calls = []
    e = _engine([("en", 0.9), ("de", 0.05)], "Translator, pause.", calls)
    assert e.process(SHORT, speak=True, uid="w1") is None
    assert e.paused is True
    assert calls and calls[0][0] == "en" and calls[0][1] == d.HOTWORDS
    assert any(x == "command" or (x == "dropped" and kw.get("code") == "command") for x, kw in ev)
    assert e.said and "Paused" in str(e.said[-1])


def test_bloßes_weckwort_antwortet_und_oeffnet_das_fenster(ev):
    e = _engine([("en", 0.9)], "Translator.", [])
    e.process(SHORT, speak=True, uid="w2")
    assert e.awake_until > 0 and e._wake_wait is True


def test_folgesatz_im_wake_fenster(ev, monkeypatch):
    e = _engine([("en", 0.9)], "slower", [])
    monkeypatch.setattr(d.time, "monotonic", lambda: 100.0)
    e.awake_until = 105.0
    e.process(SHORT, speak=True, uid="w3")
    assert e.rate < 0


def test_englisch_ohne_weckwort_wird_wie_bisher_verworfen(ev):
    e = _engine([("en", 0.9)], "Where is the station?", [])
    assert e.process(SHORT, speak=True, uid="w4") is None
    assert not e.paused
    assert [kw for x, kw in ev if x == "dropped"][-1].get("code") != "command"


def test_lange_aeusserung_und_unwahrscheinliches_englisch_kosten_keine_zusatzerkennung(ev):
    calls = []
    e = _engine([("en", 0.9)], "Translator, pause", calls)
    e.process(LONG, speak=True, uid="w5")
    assert calls == [] and not e.paused
    calls2 = []
    e2 = _engine([("de", 0.95), ("en", 0.01)], "Translator, pause", calls2)
    e2.process(SHORT, speak=False, uid="w6")
    assert not any(l == "en" for l, _ in calls2) and not e2.paused


def test_mit_englisch_im_paar_bleibt_der_alte_weg(ev, monkeypatch):
    d.set_pair(*d.DEFAULT_PAIR)
    called = []
    monkeypatch.setattr(d.Engine, "_outside_pair_command", lambda *a, **k: called.append(1) or True)
    e = _engine([("en", 0.9)], "Translator, pause.", [])
    e.translate_dir = {"en": True, "th": True}
    e.process(SHORT, speak=False, uid="w7")
    assert called == [] and e.paused is True       # der bekannte Pfad führt den Befehl aus
