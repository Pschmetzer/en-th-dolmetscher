"""Tempo: kurzes Whisper-Fenster, Vorab-Kette (Erkennung -> Übersetzung -> Stimme), kurze Störgeräusche."""
import collections
import queue
import threading
import time
import types
import urllib.error

import numpy as np

import dolmetscher as d


def test_trim_window_kuerzt_nur_die_polsterung():
    def width(speech, shape=(128, 3000)):
        mel = np.zeros(shape, dtype=np.float32)
        mel[..., :speech] = 0.5
        return d.trim_window(mel).shape
    assert width(250) == (128, d.WIN_MIN) and width(0) == (128, d.WIN_MIN)
    assert width(1500) == (128, 1600) and width(3000) == (128, 3000)
    assert width(1500, (1, 80, 3000)) == (1, 80, 1600)


def test_fertiger_satz_wartet_auf_laufende_vorab_uebersetzung(monkeypatch):
    calls, go, begun, order = [], threading.Event(), threading.Event(), []

    def google(text, src, dst):
        calls.append(text)
        begun.set()
        go.wait(3)
        return "ห้องน้ำอยู่ที่ไหน"
    monkeypatch.setattr(d, "google_translate", google)
    monkeypatch.setattr(d, "_CACHE", collections.OrderedDict())
    monkeypatch.setitem(d.LLM, "on", False)
    monkeypatch.setitem(d.PRIVATE, "on", False)
    args = ("Where is the toilet?", "en", "th")
    pre = threading.Thread(target=d.pretranslate, args=args, kwargs={"then": lambda out: order.append("stimme")})
    pre.start()
    assert begun.wait(3)
    threading.Timer(0.1, go.set).start()
    out = d._translate(*args)
    order.append("satz")
    pre.join(3)
    assert (out[0] if isinstance(out, tuple) else out) == "ห้องน้ำอยู่ที่ไหน"
    assert calls == [args[0]] and order == ["stimme", "satz"] and not d._PRE_RUN


def test_google_sperre_macht_pause_und_vorab_anfragen_sind_begrenzt(monkeypatch):
    calls, events = [], []

    def google(text, src, dst):
        calls.append(text)
        if sperre:
            raise urllib.error.HTTPError("u", 302, "Found", {"Location": "https://www.google.com/sorry/index?x"}, None)
        return "ครับ"
    monkeypatch.setattr(d, "google_translate", google)
    monkeypatch.setattr(d, "mymemory_translate", lambda *a: "ห้องน้ำอยู่ที่ไหน")
    monkeypatch.setattr(d, "emit", lambda ev, **k: events.append(ev))
    monkeypatch.setattr(d, "_CACHE", collections.OrderedDict())
    monkeypatch.setitem(d.LLM, "on", False)
    monkeypatch.setitem(d.PRIVATE, "on", False)
    sperre, meta = True, {}
    assert not d.pretranslate("Where is the toilet?", "en", "th")
    d._translate("Where is the toilet?", "en", "th", meta=meta)
    # kein zweites Anklopfen, kein falscher WLAN-Hinweis
    assert len(calls) == 1 and meta["provider"] == "mymemory" and events == []
    assert 50 < d._PROV["google"]["until"] - time.monotonic() <= 60
    d.reset_net_backoff()
    calls.clear()
    sperre = False
    for i in range(d.PRE_PER_MIN + 5):
        d.pretranslate(f"Sentence number {i}", "en", "th")
    assert len(calls) == d.PRE_PER_MIN


def test_vorab_stimme_wird_uebernommen_und_ueberholte_beendet(monkeypatch):
    made = []

    class Stream:
        cached = b"x"

        def __init__(self, text, voice, rate):
            self.key, self.cancelled = (voice, rate, text), False
            made.append(self)

        def cancel(self):
            self.cancelled = True
    monkeypatch.setattr(d, "EdgeStream", Stream)
    sp = d.Speaker.__new__(d.Speaker)
    sp.cond, sp.items, sp.busy = threading.Condition(), collections.deque(), False
    sp.eng = types.SimpleNamespace(tts="edge", mute=False, rate=0, voice_for=lambda lang: "v-" + lang)
    gen = d.CANCEL["gen"]
    sp.prefetch("I am tired.", "en", gen)
    sp.prefetch("I am tired and hungry.", "en", gen)                # weitergesprochen
    sp.prefetch("I am tired and hungry.", "en", gen)                # gleiche Fassung: keine zweite Anfrage
    assert len(made) == 2 and made[0].cancelled and not made[1].cancelled
    assert sp._prepare("I am tired and hungry.", "en", 0)[0] is made[1] and sp.ahead is None
    assert sp._prepare("I am tired and hungry.", "en", 0)[0] is made[2]
    sp.prefetch("Something else.", "en", gen)
    sp.flush()                                                      # Stopp: beenden, und danach nichts mehr anfordern
    assert made[3].cancelled and sp.ahead is None
    sp.prefetch("Something else.", "en", gen)
    sp.eng.mute = True
    sp.prefetch("Something else.", "en", d.CANCEL["gen"])
    assert len(made) == 4


def test_vorab_stimme_nur_fuer_die_neueste_fassung(monkeypatch):
    jobs, heard = [], []
    monkeypatch.setattr(d, "_BG_POOL", types.SimpleNamespace(submit=lambda fn, *a: jobs.append(a)))
    monkeypatch.setattr(d, "google_translate", lambda *a: "ผมเหนื่อยและหิว")
    monkeypatch.setattr(d, "_CACHE", collections.OrderedDict())
    monkeypatch.setitem(d.LLM, "on", False)
    monkeypatch.setitem(d.PRIVATE, "on", False)
    e = d.Engine.__new__(d.Engine)
    e.translate_dir, e.polite = {}, "krub"
    e.speaker = types.SimpleNamespace(prefetch=lambda text, lang, gen: heard.append(text))
    for text in ("I am tired", "I am tired and hungry", "I am tired and hungry"):    # weitergesprochen, dann Atmen
        assert e._pretranslate(text, "en")
    for job, out in zip(jobs, ("ผมเหนื่อย", "ผมเหนื่อยและหิว", None)):         # die dritte entfällt (läuft schon)
        if out:
            job[4](out)
    assert len(heard) == 1 and "หิว" in heard[0]
    e.paused = True                                                 # „Pause“: weder Google noch die Stimme
    assert not d.pretranslate(*jobs[-1])
    jobs[-1][4]("ผมเหนื่อยและหิว")
    e.paused = False
    assert len(heard) == 1 and d.pretranslate(*jobs[-1]) and len(heard) == 2
    d._CACHE.clear()
    assert e._pretranslate("I am tired and hungry", "en", lambda: False)          # inzwischen weitergesprochen
    assert not d.pretranslate(*jobs[-1]) and len(heard) == 2
    jobs.pop()
    d.CANCEL["gen"] += 1                                            # Stopp oder „clear“ ebenso
    assert not d.pretranslate(*jobs[-1]) and len(heard) == 2
    assert not e._pretranslate("Translator, pause", "en")                         # Sprachbefehle gehen nie hinaus
    monkeypatch.setattr(d, "PAIR", ["de", "th"])
    assert not e._pretranslate("Translator, Pause.", "de")


def test_thai_stimme_doppelt_und_nach_fehlschlag_noch_einmal(monkeypatch):
    made = []

    def request(self):
        q = d.StreamQueue()
        q.put(RuntimeError("Netz weg") if len(made) < 2 else b"ton")
        made.append(q)
        return q
    monkeypatch.setattr(d.EdgeStream, "_request", request)
    s = d.EdgeStream("ข้อความใหม่", "th-TH-NiwatNeural", "+5%")
    assert len(made) == 2
    assert s.first()[0] == b"ton" and len(made) == 3                # beide Anfragen gescheitert: ein neuer Versuch
    d.EdgeStream("a new sentence", "en-US-AriaNeural", "+5%")
    assert len(made) == 4


def test_stumme_stimme_haelt_nicht_jeden_satz_auf(monkeypatch):
    waits, sound, ready = [], [], ["/tmp/x.aiff"]
    local = types.SimpleNamespace(voice="Kanya", ready_path=lambda *a, **k: ready[0], cleanup=lambda: None)

    def play(stream, volume, on_start=None, cancelled=None, deadline=None):
        waits.append(deadline)
        if not sound:
            raise RuntimeError("edge-tts lieferte keine Audiodaten")
        return {"first_chunk_s": 0.4, "cached": False}
    monkeypatch.setattr(d, "edge_play", play)
    monkeypatch.setattr(d, "emit", lambda *a, **k: None)
    monkeypatch.setattr(d, "wait_quiet", lambda **k: 0.0)
    monkeypatch.setattr(d, "run_cancellable", lambda *a, **k: None)
    monkeypatch.setattr(d.PLAYER, "run", lambda *a: 0)
    monkeypatch.setattr(d, "EDGE_FIRST", collections.deque())
    e = d.Engine.__new__(d.Engine)
    e.mute, e.tts, e.volume, e.rate, e.polite, e.voices = False, "edge", 1.0, 0, "ka", {}

    def wait(voice="th-TH-PremwadeeNeural"):
        e.speak("ค่ะ", "th", stream=types.SimpleNamespace(voice=voice, cached=None), local=local)
        return waits[-1]
    assert [wait(), wait(), wait(), wait()] == [d.TTS_RACE, d.TTS_RACE, 0.05, 0.05]
    assert wait("th-TH-NiwatNeural") == d.TTS_RACE                  # die andere Stimme ist nicht betroffen
    ready[0] = None
    assert wait() == d.TTS_RACE                                     # ohne Ersatzstimme lohnt das Warten
    ready[0] = "/tmp/x.aiff"

    monkeypatch.setattr(d, "EdgeStream", lambda text, voice, rate: types.SimpleNamespace(
        voice=voice, cached=None, audio="erster Ton"))
    sp = d.Speaker.__new__(d.Speaker)
    sp.cond, sp.eng = threading.Condition(), e
    sp._local_voice = lambda s, lang, boost, audio: audio
    assert sp._prepare("ค่ะ", "th", 0)[1] is None                   # Ersatzstimme sofort rendern, nicht erst abwarten
    monkeypatch.setattr(d, "VOICE_RETRY", 0)
    assert wait() == d.TTS_RACE                                     # nach einer Weile wieder die volle Frist …
    monkeypatch.setattr(d, "VOICE_RETRY", 120)
    missed = dict(d.VOICE_MISS)
    assert wait() == 0.05 and d.VOICE_MISS == missed                # … aber nur für einen Satz
    sound.append(True)
    wait()                                                          # Ton war rechtzeitig da: Ausfall vorbei
    assert wait() == d.TTS_RACE
    assert sp._prepare("ค่ะ", "th", 0)[1] == "erster Ton"


def test_kurzes_geraeusch_haelt_die_ausgabe_nicht_auf(monkeypatch):
    def heard(voiced):
        probs = iter([0.0] * 3 + [0.9] * voiced)
        monkeypatch.setattr(d, "StreamVAD", type("VAD", (), {
            "N": 512, "reset": lambda self: None, "__call__": lambda self, f: next(probs, 0.0)}))
        monkeypatch.setitem(d.FAST, "pre", False)
        flag = types.SimpleNamespace(hits=0, clear=lambda: None, is_set=lambda: False)
        flag.set = lambda: setattr(flag, "hits", flag.hits + 1)
        monkeypatch.setattr(d, "HEARING", flag)
        frames = queue.Queue()
        for i in range(60):
            frames.put((np.full(512, 0.1, dtype=np.float32), 1000.0 + i * 512 / d.SR))
        frames.put((np.zeros(0, dtype=np.float32), 0.0))
        d.segmenter(frames.get, queue.Queue())
        return flag.hits > 0
    assert not heard(2) and heard(10)


def test_ausgabe_wartet_am_satzanfang_ob_es_sprache_wird(monkeypatch):
    monkeypatch.setattr(d, "HEARING", threading.Event())
    monkeypatch.setitem(d.LET_FINISH, "s", 0.0)
    monkeypatch.setitem(d.ONSET, "t", 0.0)
    assert d.wait_quiet() < 0.1
    d.ONSET["t"] = time.time()                                      # ein Klick hält nur kurz auf …
    assert 0.1 < d.wait_quiet() < 1.0
    d.ONSET["t"] = time.time()                                      # … ein Satz, bis er zu Ende ist
    threading.Timer(0.1, d.HEARING.set).start()
    threading.Timer(0.6, d.HEARING.clear).start()
    assert d.wait_quiet() > 0.5
