import dolmetscher as d
from dolmetscher import looks_like_laugh_noise as f


def test_laughter_as_words_dropped():
    assert f("Recover, recover, recover.", 2.0, -0.5)
    assert not f("Okay, wait.", 1.4, -0.9)


def test_real_sentences_kept():
    assert not f("Where is the toilet?", 1.8, -0.3)
    assert not f("I need to fix it when we giggle that it doesn't count as words", 4.5, -0.9)
    assert not f("Thank you", 1.0, -0.3)


def test_dreimal_gesagte_antworten_sind_kein_lachen():
    for t in ("No, no, no.", "Yes, yes, yes.", "Okay, okay, okay.", "5, 5, 5.",
              "ไม่ไม่ไม่", "ได้ได้ได้", "ใช่ใช่ใช่", "ไม่ได้ไม่ได้ไม่ได้"):
        assert not f(t, 2.0, -0.45), t
    for t in ("Recover, recover, recover.", "Ha ha ha.", "Boo, boo, boo."):
        assert f(t, 2.0, -0.45), t


def test_555_in_der_telefonnummer_ist_kein_lachen():
    assert d.said_555("โทรศูนย์แปดหนึ่งห้าห้าห้าหนึ่งสองสามสี่") == "โทร0815551234"
    assert not d.LAUGH["th"].search("โทร0815551234")
    assert d.said_555("ศูนย์แปดหนึ่งหนึ่งหนึ่งหนึ่งสองสามสี่ห้า") == "0811112345"
    unchanged = "เบอร์ศูนย์แปดหนึ่งสองสามสี่ห้าหกเจ็ดแปด"
    assert d.said_555(unchanged) == unchanged
    for t in ("ตลกมากห้าห้าห้า", "เจอกันตีสองห้าห้าห้า"):
        assert d.said_555(t) == t.replace("ห้าห้าห้า", "555") and d.LAUGH["th"].search(d.said_555(t))
