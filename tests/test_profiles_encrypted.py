"""Stimmprofile verschlüsselt ablegen [dc-task:0369976335]."""
import pytest

import profiles


@pytest.fixture
def pdir(tmp_path, monkeypatch):
    d = tmp_path / "profiles"
    monkeypatch.setattr(profiles, "PROFILE_DIR", str(d))
    monkeypatch.setitem(profiles._PW, "pw", None)
    profiles.LOCKED.clear()
    yield d
    profiles.set_password(None)


def _p(name):
    return {"name": name, "lang": "en", "embedding": [1.0, 0.0]}


def test_encrypted_roundtrip_and_no_plaintext(pdir):
    profiles.set_password("geheim-123")
    profiles.save_profile(_p("Anna"))
    raw = next(f for f in pdir.iterdir() if f.name.endswith(".json")).read_bytes()
    assert b"Anna" not in raw and b"embedding" not in raw
    assert profiles.get_profile("Anna")["lang"] == "en"


def test_locked_without_or_with_wrong_password_never_quarantined(pdir):
    profiles.set_password("geheim-123")
    profiles.save_profile(_p("Anna"))
    for pw in (None, "falsch"):
        profiles.set_password(pw)
        assert profiles.get_profile("Anna") is None
    assert profiles.LOCKED
    assert not [f for f in pdir.iterdir() if f.name.endswith(".bad")]
    profiles.set_password("geheim-123")
    assert profiles.get_profile("Anna") is not None


def test_plaintext_profile_stays_readable_and_is_encrypted_on_next_save(pdir):
    profiles.save_profile(_p("Anna"))
    profiles.set_password("geheim-123")
    p = profiles.get_profile("Anna")
    assert p is not None
    profiles.save_profile(p)
    raw = next(f for f in pdir.iterdir() if f.name.endswith(".json")).read_bytes()
    assert b"embedding" not in raw
