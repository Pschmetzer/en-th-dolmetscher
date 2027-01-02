"""Neue Engine-Teile ohne Mikrofon, Lautsprecher und Netz: Übersetzungskette, Cache, Thai-Formen,
Satzteilung, Normalisierung, Halluzinationsfilter, Live-Steuerung, Sprecher-Warteschlange."""
import collections
import json
import queue
import threading
import time
import types

import numpy as np
import pytest

import dolmetscher as d


@pytest.fixture(autouse=True)
def _iso(monkeypatch):
    class Null:
        def info(self, s):
            pass
    monkeypatch.setattr(d, "_logger", lambda: Null())
    monkeypatch.setattr(d, "_CACHE", d.collections.OrderedDict())
    monkeypatch.setitem(d.LLM, "on", False)
    monkeypatch.setitem(d.LLM, "client", None)
    events = []
    monkeypatch.setattr(d, "emit", lambda ev, **kw: events.append((ev, kw)))
    return events


def _google(text):
    return {"x": 0, "data": [[[text, "src"]]]}


def test_translate_cache_skips_second_request(monkeypatch):
    calls = []

    def gj(url, timeout=0):
        calls.append(url)
        return [[["Hello", "x"]]]
    monkeypatch.setattr(d, "_get_json", gj)
    meta = {}
    assert d.translate("สวัสดี", "th", "en", meta=meta) == "Hello" and meta["provider"] == "google"
    meta = {}
    assert d.translate("สวัสดี ", "th", "en", meta=meta) == "Hello" and meta.get("cached")
    assert len(calls) == 1


def test_google_untranslated_falls_back_to_mymemory(monkeypatch):
    def gj(url, timeout=0):
        if "googleapis" in url:
            return [[["Hello there", "x"]]]          # kein Thai -> unübersetzt
        return {"responseData": {"translatedText": "สวัสดีครับ"}, "responseStatus": 200}
    monkeypatch.setattr(d, "_get_json", gj)
    meta = {}
    assert d.translate("Hello there", "en", "th", meta=meta) == "สวัสดีครับ"
    assert meta["provider"] == "mymemory"


def test_claude_used_when_enabled_and_falls_back(monkeypatch):
    monkeypatch.setitem(d.LLM, "on", True)
    monkeypatch.setattr(d, "llm_available", lambda: True)
    seen = {}

    def fake_claude(text, src, dst, history, alts, polite):
        seen.update(history=history, alts=alts)
        return "I'm sleepy."
    monkeypatch.setattr(d, "claude_translate", fake_claude)
    meta = {}
    out = d.translate("ฉันม่วงนอน", "th", "en", history=(("en", "Hi", "สวัสดี"),), alts=("ฉันง่วงนอน",), meta=meta)
    assert out == "I'm sleepy." and meta["provider"] == "claude" and seen["alts"] == ("ฉันง่วงนอน",)

    def broken(*a):
        raise RuntimeError("timeout")
    monkeypatch.setattr(d, "claude_translate", broken)
    monkeypatch.setattr(d, "_get_json", lambda url, timeout=0: [[["Good night", "x"]]])
    meta = {}
    assert d.translate("ราตรีสวัสดิ์", "th", "en", meta=meta) == "Good night" and meta["provider"] == "google"


def test_claude_translate_builds_request(monkeypatch):
    sent = {}

    class Msgs:
        def create(self, **kw):
            sent.update(kw)
            return types.SimpleNamespace(stop_reason="end_turn",
                                         content=[types.SimpleNamespace(type="thinking"),
                                                  types.SimpleNamespace(type="text", text="“ง่วงนอนครับ”")])
    monkeypatch.setattr(d, "llm_client", lambda: types.SimpleNamespace(messages=Msgs()))
    out = d.claude_translate("I'm sleepy", "en", "th", history=[("th", "ไปไหน", "Where are you going?")],
                             alts=["I am sleepy"], polite="krub")
    assert out == "ง่วงนอนครับ"
    assert sent["model"] == d.LLM["model"] and sent["output_config"] == {"effort": "low"}
    body = sent["messages"][0]["content"]
    assert "ไปไหน" in body and "I am sleepy" in body and "ครับ" in body


def test_fix_thai_question_particle_female():
    assert d.fix_thai("ห้องน้ำอยู่ที่ไหนค่ะ", "ka") == "ห้องน้ำอยู่ที่ไหนคะ"
    assert d.fix_thai("ขอบคุณค่ะ", "ka") == "ขอบคุณค่ะ"
    assert d.fix_thai("ราคาเท่าไหร่ ไหมค่ะ", "ka").endswith("ไหมคะ")
    assert d.fix_thai("คุณ/ท่านสบายดีไหม", "krub") == "คุณสบายดีไหม"


def test_split_sentences():
    assert d.split_sentences("Short one.", "en") == ["Short one."]
    long_en = "This is the first sentence of a long answer. And here comes the second one, a bit longer. Third!"
    parts = d.split_sentences(long_en, "en")
    assert len(parts) >= 2 and " ".join(parts) == long_en
    long_th = "วันนี้อากาศดีมากเลยครับ เราไปเที่ยวทะเลกันไหม แล้วค่อยกลับมากินข้าวเย็นที่บ้าน"
    assert "".join(d.split_sentences(long_th, "th")).replace(" ", "") == long_th.replace(" ", "")


def test_normalize_caps_gain_and_peak():
    quiet = (np.random.default_rng(0).standard_normal(16000) * 0.001).astype(np.float32)
    out, pk = d.normalize(quiet)
    assert np.sqrt(np.mean(out ** 2)) <= 0.0101 + 1e-6          # höchstens 10x
    loud = np.full(16000, 0.5, dtype=np.float32)
    assert np.max(np.abs(d.normalize(loud)[0])) <= 0.95 + 1e-6


def test_hallucination_filter():
    seg = types.SimpleNamespace(compression_ratio=3.1)
    assert d.looks_hallucinated("ha ha ha ha ha ha", 2.0, [seg]) == "wiederholung"
    ok = types.SimpleNamespace(compression_ratio=1.2)
    assert d.looks_hallucinated("x" * 200, 1.0, [ok]) == "zu schnell"
    assert d.looks_hallucinated("Where is the station?", 2.0, [ok]) is None


def _eng():
    e = types.SimpleNamespace(translate_dir={"en": True, "th": True}, lock="auto", polite="krub", mute=False,
                              paused=False, rate=0, volume=1.0, voices={"en": None, "th": None}, earcons=False)
    e.stop_speaking = lambda: setattr(e, "stopped", True)
    e.say_phrase = lambda t, lg: setattr(e, "phrase", (t, lg))
    e.retranslate = lambda i, t, lg: setattr(e, "fixed", (i, t, lg))
    return e


def test_apply_control_live_settings(monkeypatch):
    monkeypatch.setattr(d, "SILENCE_END", 0.8)
    monkeypatch.setitem(d.VAD, "start", 0.5)
    e = _eng()
    assert d.apply_control(e, {"rate": 80, "volume": 5, "silence": 1.2, "sensitivity": "high",
                               "voice_th": "th-TH-PremwadeeNeural", "voice_en": "bad; rm -rf",
                               "earcons": True, "stop_speaking": True}) is None
    assert e.rate == 50 and e.volume == 2.0 and d.SILENCE_END == 1.2 and d.VAD["start"] == 0.3
    assert e.voices == {"en": None, "th": "th-TH-PremwadeeNeural"} and e.earcons and e.stopped
    job = d.apply_control(e, {"say": {"text": "Thank you", "lang": "en"}})
    job()
    assert e.phrase == ("Thank you", "en")
    d.apply_control(e, {"retranslate": {"id": "u3", "text": "ฉันง่วงนอน", "lang": "th"}})()
    assert e.fixed == ("u3", "ฉันง่วงนอน", "th")


def test_quietest_cut_finds_pause():
    N = d.StreamVAD.N
    loud = [np.full(N, 0.3, dtype=np.float32) for _ in range(100)]
    loud[80] = np.zeros(N, dtype=np.float32)
    assert d.quietest_cut(loud) == 81


def test_speaker_skips_when_far_behind(monkeypatch, _iso):
    played = []
    gate = threading.Event()

    class E:
        tts, mute, rate, volume = "say", False, 0, 1.0

        def voice_for(self, lang):
            return "x"

        def speak(self, text, lang, stream=None, on_start=None, boost=0, cancelled=None, local=None):
            gate.wait(2)
            on_start and on_start(0.1)
            played.append((text, boost))
    sp = d.Speaker(E())
    monkeypatch.setitem(d._QSTATE, "speaker", sp)
    for i in range(6):
        sp.add(f"s{i}", "en", f"u{i}")
    gate.set()
    sp.wait_idle(5)
    done = [kw for ev, kw in _iso if ev == "speak_done"]
    skipped = [x["id"] for x in done if x["skipped"]]
    assert skipped and "u5" not in skipped                       # das Neueste wird immer vorgelesen
    assert played[-1][0] == "s5" and any(b > 0 for _, b in played)   # Aufhol-Tempo
    assert len(done) == 6


def test_speaker_flush_reports_skipped(monkeypatch, _iso):
    gate, started = threading.Event(), threading.Event()

    class E:
        tts, mute, rate, volume = "say", False, 0, 1.0

        def voice_for(self, lang):
            return "x"

        def speak(self, *a, **k):
            started.set()
            gate.wait(2)
    sp = d.Speaker(E())
    sp.add("a", "en", "a1")
    assert started.wait(5)                           # "a" wird gerade gesprochen (statt fester Wartezeit)
    sp.add("b", "en", "b1")
    assert sp.flush()
    gate.set()
    sp.wait_idle(3)
    assert ("speak_done", {"id": "b1", "skipped": True, "interrupted": True}) in _iso


def test_stop_during_wait_cancels_part(monkeypatch, _iso):
    """Stopp, während noch auf den ersten Ton gewartet wird, bricht die Ausgabe ab (Review-Punkt 1)."""
    waiting, played = threading.Event(), []

    class E:
        tts, mute, rate, volume = "say", False, 0, 1.0

        def voice_for(self, lang):
            return "x"

        def speak(self, text, lang, stream=None, on_start=None, boost=0, cancelled=None, local=None):
            waiting.set()
            t = time.time()
            while time.time() - t < 2 and not cancelled():
                time.sleep(0.01)
            if not cancelled():
                played.append(text)
    sp = d.Speaker(E())
    long = "This is the first sentence of a long answer. And here comes the second one, a bit longer."
    sp.add(long, "en", "x1")
    assert waiting.wait(2)
    sp.flush()
    sp.wait_idle(3)
    assert played == []
    assert ("speak_done", {"id": "x1", "skipped": False, "interrupted": True}) in _iso
    assert not any(ev == "speaking" for ev, _ in _iso)


def test_alts_are_masked_without_log_text(monkeypatch):
    seen = []

    class L:
        def info(self, s):
            seen.append(json.loads(s))
    monkeypatch.setattr(d, "_logger", lambda: L())
    monkeypatch.setattr(d, "LOG_TEXT", False)
    d.log({"alts": ["geheim"], "lang": "th"})
    assert seen == [{"alts": ["<6 Zeichen>"], "lang": "th"}]


def test_claude_truncated_is_error(monkeypatch):
    class Msgs:
        def create(self, **kw):
            return types.SimpleNamespace(stop_reason="max_tokens",
                                         content=[types.SimpleNamespace(type="text", text="halb")])
    monkeypatch.setattr(d, "llm_client", lambda: types.SimpleNamespace(messages=Msgs()))
    with pytest.raises(RuntimeError, match="max_tokens"):
        d.claude_translate("x", "en", "th")


def test_work_loop_handles_audio_and_jobs(monkeypatch, _iso):
    """Regression: Audio-Tupel (numpy-Array vorn) dürfen nicht mit "job" verglichen werden –
    das ließ die Engine nach jedem gesprochenen Satz abstürzen."""
    seen = []

    class E:
        speaker = types.SimpleNamespace(pending=lambda: 0)

        def process(self, audio, speak=True, rms=None, uid=None, **kw):
            seen.append(("audio", audio.size, uid))
            if audio.size == 8000:
                raise RuntimeError("kaputt")
    q = queue.Queue()
    q.put((np.zeros(16000, dtype=np.float32), 0.05, time.time(), "vad"))
    q.put(("job", lambda: seen.append(("job",))))
    q.put((np.zeros(8000, dtype=np.float32), 0.05, time.time(), "vad"))
    q.put((np.zeros(4000, dtype=np.float32), 0.05, time.time(), "vad"))
    q.put(None)
    d.work_loop(E(), q, speak=False)
    assert [x[0] for x in seen] == ["audio", "job", "audio", "audio"]
    assert any(ev == "dropped" and kw.get("reason") == "fehler" for ev, kw in _iso)


def test_stt_caps_tokens_and_disables_temperature_fallback():
    """Regression: ohne Token-Grenze und mit Temperatur-Fallback brauchte ein 2-s-Satz 60 s."""
    seen = {}

    class M:
        def transcribe(self, audio, **kw):
            seen.update(kw)
            return iter([types.SimpleNamespace(text="สวัสดี ครับ", avg_logprob=-0.2)]), None
    e = types.SimpleNamespace(m=M(), m_en=None, m_th=M(), beam=3)
    text, lp, _ = d.Engine._stt(e, np.zeros(2 * d.SR, dtype=np.float32), "th")
    assert text == "สวัสดีครับ" and seen["temperature"] == 0.0 and seen["max_new_tokens"] <= 60
    d.Engine._stt(e, np.zeros(18 * d.SR, dtype=np.float32), "th")
    assert seen["max_new_tokens"] >= 250                      # lange Sätze passen hinein
    d.Engine._stt(e, np.zeros(2 * d.SR, dtype=np.float32), "en", quick=True)
    assert seen["beam_size"] == 1


def test_tts_cache_serves_without_request(monkeypatch):
    key = ("v", "+5%", "Thank you")
    monkeypatch.setitem(d.TTS_CACHE, key, b"MP3")
    st = d.EdgeStream("Thank you", "v", "+5%")
    assert st.cached == b"MP3" and st.futs == []
    assert st.first(0.1)[0] == b"MP3"


def test_race_falls_back_to_prepared_local_voice(monkeypatch, tmp_path):
    monkeypatch.setattr(d, "NULL_AUDIO", True)
    monkeypatch.setattr(d, "TTS_RACE", 0.2)
    aiff = tmp_path / "x.aiff"
    aiff.write_bytes(b"x")

    class SlowStream:
        voice, cached, text = "edge", None, "hi"

        def first(self, deadline=None, cancelled=None):
            assert deadline == 0.2
            raise RuntimeError("edge-tts lieferte keine Audiodaten")

        def cancel(self):
            pass
    local = types.SimpleNamespace(voice="Samantha", ready_path=lambda timeout=6.0, cancelled=None: str(aiff))
    started = []
    e = types.SimpleNamespace(mute=False, tts="edge", volume=1.0, rate=0)
    d.Engine.speak(e, "hi", "en", stream=SlowStream(), on_start=started.append, local=local)
    assert started, "lokale Stimme hat nicht übernommen"


def _fake_engine(calls):
    class Det:
        def detect_language(self, audio=None, language_detection_segments=2):
            calls.append("detect")
            return "en", 0.95, [("en", 0.95), ("de", 0.02)]
    e = d.Engine.__new__(d.Engine)
    e.m_det, e.spk, e.lock, e.paused, e.awake_until = Det(), None, "auto", False, 0.0
    e.translate_dir = {"en": True, "th": True}

    def fake_stt(audio, lang, hotwords=None, model=None, quick=False):
        calls.append(("stt", lang, quick))
        return "Where is the station?", -0.2, [types.SimpleNamespace(compression_ratio=1.1)]
    e._stt = fake_stt
    e.deliver = lambda uid, lang, text, *a, **k: calls.append(("deliver", uid, text)) or (lang, text, "x")
    return e


def test_prerecognition_is_reused_only_for_same_version(monkeypatch):
    monkeypatch.setitem(d.FAST, "endpoint", True)
    calls = []
    e = _fake_engine(calls)
    audio = np.full(d.SR * 2, 0.05, dtype=np.float32)
    e.prerecognize("u1", 0, audio)
    assert d.EARLY_END.get("u1") == 0                     # Englisch mit Fragezeichen -> sofort fertig
    n = len(calls)
    e.process(audio, speak=False, uid="u1", version=0)
    assert calls[n:] == [("deliver", "u1", "Where is the station?")]   # keine zweite Erkennung
    e.prerecognize("u2", 0, audio)
    n = len(calls)
    e.process(audio, speak=False, uid="u2", version=1)    # weitergesprochen -> neu erkennen
    assert "detect" in calls[n:] and ("stt", "en", False) in calls[n:]
    assert "u1" not in d.PRE and "u2" not in d.PRE


def test_squash_repeats():
    from dolmetscher import squash_repeats as q
    assert q("สติ๊กฮ่าาาาาาาาาาาาา") == "สติ๊กฮ่าาา"
    assert q("ha ha ha ha ha ha ha") == "ha ha ha"
    assert q("5000000") == "5000000"
    assert q("ไปไหนมาครับ") == "ไปไหนมาครับ"


def test_lachen_wird_nicht_uebersetzt(monkeypatch):
    import dolmetscher as d
    monkeypatch.setattr(d, "_translate", lambda t, *a, **k: f"<{t}>")
    assert d.translate("555", "th", "en") == "haha"
    assert d.translate("ตลกมาก 555", "th", "en") == "<ตลกมาก> haha"
    assert d.translate("haha you are funny", "en", "th") == "<you are funny> 555"
    assert d.translate("ราคา 5550 บาท", "th", "en") == "<ราคา 5550 บาท>"


def test_rolle_schwellen():
    import numpy as np, profiles
    class S(profiles.SpeakerID):
        def __init__(self, sim):
            self.sim = sim
            self.profiles = [{"name": "ich", "lang": "en", "embedding": [1.0, 0.0]}]
        def embed(self, a):
            return np.array([self.sim, np.sqrt(1 - self.sim ** 2)], dtype=np.float32)
    kurz, lang = np.zeros(int(0.8 * 16000), np.float32), np.zeros(3 * 16000, np.float32)
    assert S(0.80).role(kurz)[0] == "me"
    assert S(0.73).role(kurz)[0] is None          # ähnliche fremde Stimme: nie "ich" erzwingen
    assert S(0.45).role(kurz)[0] == "other"
    assert S(0.53).role(lang)[0] == "other"
    assert S(0.80).role(np.zeros(4000, np.float32))[0] is None   # zu kurz


def test_rolle_zwei_profile_entscheidung():
    from profiles import decide_role as r
    me_min = 0.76
    assert r(0.80, 0.40, 2.0, me_min) == ("me", "profil ich")
    assert r(0.66, 0.50, 2.0, me_min)[0] == "me"             # Vergleich: klar näher an mir
    assert r(0.45, 0.70, 2.0, me_min)[0] == "other"          # klar näher an ihr
    assert r(0.60, 0.58, 2.0, me_min) == (None, "unklar")    # zu knapp, kein Vorgänger
    assert r(0.68, 0.64, 2.0, me_min, prev="me")[0] == "me"  # knapp + gleicher Sprecher davor
    assert r(0.62, 0.58, 2.0, me_min, prev="me")[0] is None  # unter 0,65 nie "ich"
    assert r(0.60, 0.64, 2.0, me_min, prev="other")[0] == "other"
    assert r(0.60, 0.45, 2.0, me_min)[0] is None             # Vergleich spricht für mich, aber zu niedrig
    # nur mein Profil: Graubereich entscheidet der Vorgänger
    assert r(0.70, None, 2.0, me_min)[0] is None
    assert r(0.70, None, 2.0, me_min, prev="me")[0] == "me"
    assert r(0.45, None, 1.0, me_min)[0] == "other"


def _lang_engine(calls, probs, texts, role=None):
    """Engine-Attrappe: feste Spracherkennung, STT-Text/logprob je Sprache, optional feste Rolle."""
    class Det:
        def detect_language(self, audio=None, language_detection_segments=2):
            calls.append("detect")
            return probs[0][0], probs[0][1], probs
    class Spk:
        profiles = []
        def lazy_embed(self, a):
            return lambda: None
        def identify(self, a, emb=None):
            return None, 0.0, {}
        def classify(self, a, prev=None, emb=None):
            return {"role": role, "how": "vergleich", "sim_me": 0.5, "sim_her": 0.5, "emb": None}
        def hotwords(self, lang, who=None, role=None):
            return None
    e = d.Engine.__new__(d.Engine)
    e.m_det, e.lock, e.paused, e.awake_until = Det(), "auto", False, 0.0
    e.spk, e.two_person = (Spk(), True) if role else (None, False)
    e.translate_dir = {"en": True, "th": True}

    def fake_stt(audio, lang, hotwords=None, model=None, quick=False):
        calls.append(("stt", lang, quick))
        t, lp = texts[lang]
        return t, lp, [types.SimpleNamespace(compression_ratio=1.1)]
    e._stt = fake_stt
    e.deliver = lambda uid, lang, text, *a, **k: (calls.append(("deliver", lang, text, k.get("role")))
                                                  or (lang, text, "x"))
    return e


def test_stimme_bestimmt_sprache_ohne_gegenprobe():
    calls = []
    texts = {"en": ("Where is the station?", -0.2), "th": ("สถานีอยู่ที่ไหน", -0.3)}
    audio = np.full(d.SR * 2, 0.05, dtype=np.float32)
    # Erkennung hört Englisch, die Stimme ist aber "andere" -> nur Thai erkennen
    e = _lang_engine(calls, [("en", 0.9), ("th", 0.05)], texts, role="other")
    e.process(audio, speak=False, uid="r1")
    assert [c for c in calls if c[0] == "stt"] == [("stt", "th", False)]
    assert calls[-1] == ("deliver", "th", "สถานีอยู่ที่ไหน", "other")
    calls.clear()
    e = _lang_engine(calls, [("th", 0.9), ("en", 0.05)], texts, role="me")
    e.process(audio, speak=False, uid="r2")
    assert [c for c in calls if c[0] == "stt"] == [("stt", "en", False)]
    assert calls[-1][:2] == ("deliver", "en")


def test_kurzes_englisch_wird_nicht_zu_thai(monkeypatch):
    # Log u21: p_en 0.67, p_th 0.001, englische Erkennung unsicher, Thai-Gegenprobe mit besserem logprob
    calls = []
    texts = {"en": ("Okay, wait.", -0.9), "th": ("โอเค เวท", -0.2)}
    e = _lang_engine(calls, [("en", 0.67), ("ko", 0.065), ("th", 0.001)], texts)
    e.process(np.full(int(d.SR * 1.4), 0.05, dtype=np.float32), speak=False, uid="u21")
    assert calls[-1][:3] == ("deliver", "en", "Okay, wait.")
    monkeypatch.setattr(d, "PAIR", ["th", "en"])               # … auch mit Englisch als Partnersprache
    e.process(np.full(int(d.SR * 1.4), 0.05, dtype=np.float32), speak=False, uid="u22")
    assert calls[-1][:3] == ("deliver", "en", "Okay, wait.")


def test_das_war_sie_erkennt_neu_auf_thai():
    calls = []
    texts = {"en": ("Where is the station?", -0.2), "th": ("สถานีอยู่ที่ไหน", -0.3)}
    e = _lang_engine(calls, [("en", 0.9)], texts)
    e.recent = collections.OrderedDict(u5=(np.zeros(d.SR, np.float32), None))
    got = {}
    e.deliver = lambda uid, lang, text, *a, **k: got.update(lang=lang, text=text, **k)
    e.reassign("u5", "other")
    assert got["lang"] == "th" and got["replaces"] == "u5" and got["role"] == "other"
    assert e.last_role[0] == "other"


def test_das_war_ich_lernt_nicht_aus_kurzem_satz():
    calls, learned = [], []
    texts = {"en": ("ok", -0.2), "th": ("โอเค", -0.3)}
    e = _lang_engine(calls, [("th", 0.9)], texts)
    e.spk = types.SimpleNamespace(me=lambda: {"name": "ich"}, partner=lambda: None,
                                  embed=lambda a: np.ones(4, np.float32),
                                  learn=lambda *a: learned.append(a))
    e.recent = collections.OrderedDict(k=(np.zeros(int(d.SR * 0.7), np.float32), None),
                                       l=(np.zeros(d.SR * 2, np.float32), None))
    e.reassign("k", "me")
    assert not learned and calls[-1][:2] == ("deliver", "en")
    e.reassign("l", "me")
    assert len(learned) == 1 and learned[0][0] == "ich"


def test_ueberholte_vorab_erkennung_wird_uebersprungen(monkeypatch):
    """Wird nach der kurzen Pause weitergesprochen, rechnet der Arbeits-Thread die alte Fassung nicht mehr."""
    monkeypatch.setattr(d, "PRE_NOW", collections.OrderedDict())
    ran = []

    class E:
        speaker = types.SimpleNamespace(pending=lambda: 0)

        def prerecognize(self, uid, version, audio):
            ran.append((uid, version))
    audio = np.zeros(8000, dtype=np.float32)
    q = queue.Queue()
    d.pre_mark("u1", 0)
    q.put(("pre", "u1", 0, audio))
    d.pre_mark("u1", 1)                     # weitergesprochen, bevor der Arbeits-Thread dran war
    q.put(("pre", "u1", 1, audio))
    q.put(("pre", "u9", 0, audio))          # ohne Eintrag (alte Aufrufer): läuft wie bisher
    q.put(None)
    d.work_loop(E(), q, speak=False)
    assert ran == [("u1", 1), ("u9", 0)]


def test_zweite_sprachpruefung_rettet_englisch_mit_akzent():
    """Kleines Modell hört Deutsch (Englisch auf Platz 2) -> das große Modell entscheidet."""
    calls = []
    e = _fake_engine(calls)

    class Small:
        def detect_language(self, audio=None, language_detection_segments=2):
            return "de", 0.64, [("de", 0.64), ("fr", 0.13), ("en", 0.12)]

    class Big:
        def __init__(self, probs):
            self.probs = probs

        def detect_language(self, audio=None, language_detection_segments=2):
            calls.append("detect2")
            return self.probs[0][0], self.probs[0][1], self.probs
    audio = np.full(d.SR * 2, 0.05, dtype=np.float32)
    e.m_det, e.m = Small(), Big([("en", 0.9), ("de", 0.05)])
    e.process(audio, speak=False, uid="u1")
    assert "detect2" in calls and ("deliver", "u1", "Where is the station?") in calls
    # das große Modell hört auch Deutsch -> bleibt verworfen
    calls.clear()
    e.m = Big([("de", 0.93), ("en", 0.03)])
    assert e.process(audio, speak=False, uid="u2") is None
    assert not any(c[0] == "deliver" for c in calls if isinstance(c, tuple))
    # starker Akzent: das kleine Modell ist sich mit Deutsch sicher, das große hört noch Englisch -> Englisch
    calls.clear()

    class Clear:
        def __init__(self, lang):
            self.lang = lang

        def detect_language(self, audio=None, language_detection_segments=2):
            return self.lang, 0.95, [(self.lang, 0.95), ("en", 0.02)]

    class Asian:
        def __init__(self, lang, p):
            self.probs = [(lang, p), ("th", 0.001)]

        def detect_language(self, audio=None, language_detection_segments=2):
            return *self.probs[0], self.probs
    e.m_det, e.m = Clear("de"), Big([("de", 0.8), ("en", 0.13)])
    e.process(audio, speak=False, uid="u3")
    assert ("deliver", "u3", "Where is the station?") in calls
    # … auch wenn die Thai-Gegenprobe die höhere log-prob hat
    calls.clear()
    e.m, stt = Big([("de", 0.48), ("en", 0.4), ("ja", 0.03), ("ko", 0.03), ("th", 0.001)]), e._stt
    e._stt = lambda a, lang, **k: ("ใครอยู่ที่สถานีรถไฟ", -0.1, []) if lang == "th" else ("Where is the station?", -0.9, [])
    e.process(audio, speak=False, uid="u3b")
    assert ("deliver", "u3b", "Where is the station?") in calls
    # … aber nicht von der anderen Stimme im Zwei-Personen-Modus: die spricht nur Thai
    e.two_person, e.spk = True, types.SimpleNamespace(
        lazy_embed=lambda a: None, identify=lambda a, emb=None: (None, 0.0, {}),
        classify=lambda a, prev=None, emb=None: {"role": "other"})
    assert e.process(audio, speak=False, uid="u3c") is None
    e.two_person, e.spk, e._stt = False, None, stt
    # Englisch mit Thai-Akzent: das kleine Modell hört Thai, aber auch Englisch -> das große entscheidet
    for small, look in (([("th", 0.63), ("en", 0.19)], True), ([("th", 0.9), ("en", 0.04)], False)):
        calls.clear()
        e._second_look(audio, small)
        assert ("detect2" in calls) is look
    # echtes Deutsch: auch das große Modell hört kein Englisch -> verworfen, und nichts geht vorab an Google
    calls.clear()
    e.m = Big([("de", 0.99), ("en", 0.005)])
    e._pretranslate = lambda *a: calls.append(("vorab", *a))
    e.prerecognize("u4", 0, audio)
    assert e.process(audio, speak=False, uid="u4", version=0) is None
    assert calls.count("detect2") == 1 and not any(c[0] in ("deliver", "vorab") for c in calls if isinstance(c, tuple))
    # fast sicheres Japanisch ist kein leises Thai: verworfen, nichts geht vorab an Google
    calls.clear()
    e._stt = lambda a, lang, **k: ("ขอโทษครับนี่คือเท่าไหร่ครับ", -0.35, [])
    e.m_det = Asian("ja", 0.987)
    e.prerecognize("u6", 0, audio)
    assert e.process(audio, speak=False, uid="u6", version=0) is None
    assert not any(c[0] in ("deliver", "vorab") for c in calls if isinstance(c, tuple))
    # … weniger sicher oder Vietnamesisch bleibt Thai: So hört Whisper leises Thai
    for lang, p in (("ja", 0.9), ("vi", 0.99)):
        calls.clear()
        e.m_det = Asian(lang, p)
        e.process(audio, speak=False, uid="u7")
        assert ("deliver", "u7", "ขอโทษครับนี่คือเท่าไหร่ครับ") in calls
    e._stt = stt
    # klar fremde Sprache ohne Verwechslungsgefahr: keine zweite Prüfung (kostet nur Zeit)
    calls.clear()
    e.m_det = Clear("ar")
    assert e.process(audio, speak=False, uid="u5") is None and "detect2" not in calls


def test_begruessungsschleife_aus_rauschen():
    for t in ("สวัสดีครับสวัสดีครับส", "สวัสดีครับสวัสดีครับสวัสดีครับ", "ขอบคุณที่ติดตามสวัสดีครับสวัสดี", "สวัสดีครับ สวัสดีครับ สวัสดี",
              "ขอบคุณที่ติดตามค่ะสวัสดีค่ะสวัสดี"):
        assert d.looks_hallucinated(t, 2.0, [], "th") == "wiederholung", t
    for t in ("สวัสดีครับ", "สวัสดีครับสวัสดีค่ะ", "สวัสดีครับสวัสดีครับ", "สวัสดีครับสวัสดีครับสบายดีไหม", "ขอบคุณที่ติดตามครับ"):
        assert not d.greeting_loop(t), t
    e = _fake_engine([])                                   # auch eine lange, schon gekürzte Schleife bleibt verworfen
    e.m_det = types.SimpleNamespace(detect_language=lambda audio=None, language_detection_segments=2: (
        "th", 0.9, [("th", 0.9), ("en", 0.01)]))
    e._stt = lambda a, lang, **k: ("สวัสดีครับ" * 6 + "ส", -0.3, [])
    audio, vorab = np.full(d.SR * 5, 0.05, dtype=np.float32), []
    assert e.process(audio, speak=False, uid="g") is None
    # was verworfen wird, geht auch nicht vorab hinaus: Schleifen und bei gesperrter Sprache die andere
    e._pretranslate = lambda text, lang, live: vorab.append(lang)
    e.prerecognize("g", 0, audio)
    e._stt = lambda a, lang, **k: ("ห้องน้ำอยู่ที่ไหนครับ", -0.3, [])
    e.lock = "en"
    e.prerecognize("g", 1, audio)
    assert vorab == []
    e.lock = "auto"
    e.prerecognize("g", 2, audio)
    assert vorab == ["th"]


def test_vorab_geht_nur_hinaus_was_auch_uebersetzt_wird(monkeypatch):
    """Was process() verwirft, darf nicht schon vorab an Google und Microsoft gegangen sein."""
    monkeypatch.setattr(d, "_SPOKEN", collections.deque(maxlen=8))
    calls, vorab = [], []
    e = _fake_engine(calls)
    e._pretranslate = lambda text, lang, live: vorab.append(text)
    audio, satz = np.full(d.SR * 2, 0.05, dtype=np.float32), "ห้องน้ำอยู่ที่ไหนครับ"

    def both(text, lp=-0.3, probs=(("th", 0.9), ("en", 0.01))):
        calls.clear()
        vorab.clear()
        e.m_det = types.SimpleNamespace(
            detect_language=lambda audio=None, language_detection_segments=2: (*probs[0], list(probs)))
        e._stt = lambda a, lang, **k: (text, lp, [])
        e.prerecognize("v", 0, audio)
        e.process(audio, speak=False, uid="v", version=0)
        assert bool(vorab) == bool(calls), (text, lp, vorab, calls)
        return bool(vorab)
    lao = (("lo", 0.6), ("th", 0.2), ("en", 0.01))
    assert both(satz) and both(satz, -0.5, lao)
    assert not both(satz, -0.9, lao)                       # Thai nur über asiatische Labels: strengere Schwelle
    assert both(satz, -0.9, (("th", 0.28), ("en", 0.1), ("lo", 0.01)))             # … sonst die normale
    e.lock = "en"                                          # nur Englisch: Thai fällt weg, auch als „Lao“ gehört
    assert not both("Where is the toilet?", -0.3, (("lo", 0.4), ("th", 0.3), ("en", 0.1)))
    e.lock = "auto"
    assert not both("Recover, recover, recover.", -0.5, (("en", 0.9), ("th", 0.01)))             # Kichern
    d.note_spoken(satz, "th")
    assert not both(satz)                                  # Echo der eigenen Stimme
    d._SPOKEN.clear()

    def stopped(a, lang, **k):                             # Stopp, während die Erkennung noch rechnet
        d.CANCEL["gen"] += 1
        return satz, -0.3, []
    e._stt = stopped
    e.prerecognize("v", 1, audio)
    assert not vorab

    def resumed(a, lang, **k):                             # weitergesprochen: der halbe Satz geht nicht hinaus
        d.pre_mark("v", 3)
        return satz, -0.3, []
    e._stt = resumed
    e.prerecognize("v", 2, audio)
    assert not vorab
    e.prerecognize("v", 3, audio)
    assert vorab == [satz]
    vorab.clear()                                          # leise und kurz: "thank you" verwirft process() als Floskel
    e._stt = lambda a, lang, **k: ("thank you", -0.3, [])
    e.m_det = types.SimpleNamespace(
        detect_language=lambda audio=None, language_detection_segments=2: ("en", 0.9, [("en", 0.9), ("th", 0.01)]))
    e.prerecognize("q", 0, audio[:d.SR], 0.005)
    assert not vorab


def test_neuerkennung_verwirft_gekuerzte_begruessungsschleife():
    audio = np.full(d.SR * 5, 0.05, dtype=np.float32)
    assert d.Engine._clean_reassigned("สวัสดีครับ" * 4, audio, [], "th") == ""


def test_ws_speak_wiederholt_mit_frischer_verbindung(monkeypatch):
    pytest.importorskip("edge_tts")
    pytest.importorskip("aiohttp")
    """Vorrats-Verbindung inzwischen vom Server geschlossen -> einmal frisch öffnen, Ton kommt trotzdem."""
    import asyncio
    import aiohttp
    T, B = aiohttp.WSMsgType.TEXT, aiohttp.WSMsgType.BINARY
    msg = lambda t, data: types.SimpleNamespace(type=t, data=data)
    head = b"Path:audio\r\n"
    audio = len(head).to_bytes(2, "big") + head + b"MP3"

    class WS:
        closed = False

        def __init__(self, msgs, fail=False):
            self.msgs, self.fail, self.sent = msgs, fail, []

        async def send_str(self, s):
            if self.fail:
                raise ConnectionResetError("zu")
            self.sent.append(s)

        async def close(self):
            self.closed = True

        def __aiter__(self):
            async def gen():
                for m in self.msgs:
                    yield m
            return gen()
    stale = WS([], fail=True)
    fresh = WS([msg(T, "Path:turn.start\r\n\r\n"), msg(B, audio), msg(T, "X:1\r\nPath:turn.end\r\n\r\n{}")])
    monkeypatch.setitem(d._WS, "pool", [(stale, time.time())])

    async def opened():
        return fresh
    monkeypatch.setattr(d, "_ws_open", opened)
    got = []

    async def run():
        r = await d._ws_speak("SSML", got.append, lambda: False)
        await asyncio.sleep(0)               # Schließen im Hintergrund laufen lassen
        return r
    assert asyncio.run(run()) is False       # nicht über den Vorrat gelaufen
    assert got == [b"MP3"] and fresh.sent == ["SSML"] and stale.closed


def test_standardstimmen_sind_schnelle_stimmen():
    assert "Multilingual" not in d.NEURAL["en"]["en"]
    assert d.NEURAL["en"]["en"] in d.VOICES["en"]
    assert all(v in d.VOICES["th"] for v in d.NEURAL["th"].values())
