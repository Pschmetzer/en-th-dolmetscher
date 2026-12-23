"""Signierter Release (tools/release_signed.py) und Erinnerung (tools/release_due.py). Ohne Netz, ohne Mac."""
import datetime
import importlib.util
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENV = {"DOLMETSCHER_SIGN_IDENTITY": "Developer ID Application: X", "DOLMETSCHER_NOTARY_PROFILE": "p"}


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RS = _load("release_signed")


def _fake(root, *, draft=True, dirty="", head="abc", build_writes=True):
    calls = []

    def runner(cmd, env=None, capture=True):
        calls.append(cmd)
        if cmd[:2] == ["git", "status"]:
            return dirty
        if cmd[:2] == ["git", "rev-parse"]:
            return head if cmd[2] == "HEAD" else "abc"
        if cmd[:3] == ["gh", "release", "view"]:
            return json.dumps({"isDraft": draft, "assets": [{"name": "Dolmetscher-2.0-unsigned.zip"}, {"name": "other.txt"}]})
        if cmd[0] == "./build.sh":
            assert env["DOLMETSCHER_SKIP_MODELS"] == "1"
            if build_writes:
                (root / "build").mkdir()
                for n in RS.asset_names("2.0"):
                    (root / "build" / n).write_text("x")
        return ""

    return runner, calls


@pytest.fixture
def root(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "2.0"\n', encoding="utf-8")
    return tmp_path


def test_uploads_then_removes_unsigned_and_never_publishes(root):
    runner, calls = _fake(root)
    assert RS.release(ENV, root=root, runner=runner) == "v2.0"
    verbs = [c[2] for c in calls if c[:2] == ["gh", "release"]]
    assert verbs == ["view", "upload", "delete-asset"]
    assert calls[-1][4] == "Dolmetscher-2.0-unsigned.zip"
    assert ["./build.sh", "--release"] in calls
    assert not any("--draft=false" in c or "--no-notarize" in c for c in calls)


@pytest.mark.parametrize("kwargs", [{"draft": False}, {"dirty": " M x"}, {"head": "other"}])
def test_aborts_before_building(root, kwargs):
    runner, calls = _fake(root, **kwargs)
    with pytest.raises(RS.Abort):
        RS.release(ENV, root=root, runner=runner)
    assert not any(c[0] == "./build.sh" or c[:3] == ["gh", "release", "upload"] for c in calls)


def test_missing_notary_profile_aborts_at_once(root):
    runner, calls = _fake(root)
    with pytest.raises(RS.Abort, match="NOTARY"):
        RS.release({"DOLMETSCHER_SIGN_IDENTITY": "x"}, root=root, runner=runner)
    assert calls == []


def test_missing_build_output_uploads_nothing(root):
    runner, calls = _fake(root, build_writes=False)
    with pytest.raises(RS.Abort, match="fehlt"):
        RS.release(ENV, root=root, runner=runner)
    assert not any(c[:3] == ["gh", "release", "upload"] for c in calls)


def test_asset_names_match_build_script():
    sh = (ROOT / "build.sh").read_text(encoding="utf-8")
    assert 'ZIP="build/Dolmetscher-$VERSION$SUFFIX.zip"' in sh and 'DMG="build/Dolmetscher-$VERSION$SUFFIX.dmg"' in sh


LOG = "# Changelog\n\n## Unreleased\n\n{}\n## 2.0 (3 March 2027)\n\n- old\n"


@pytest.mark.parametrize("entries,today,due", [
    ("- a\n- b\n", datetime.date(2027, 3, 31), True),
    ("- a\n", datetime.date(2027, 3, 30), False),
    ("", datetime.date(2027, 6, 1), False),
])
def test_release_due(entries, today, due):
    body = _load("release_due").reminder(LOG.format(entries), today, 28)
    assert bool(body) == due
    if due:
        assert "2.0" in body and "2 Einträge" in body


def test_release_due_needs_a_dated_release():
    with pytest.raises(ValueError):
        _load("release_due").reminder("## Unreleased\n\n- a\n", datetime.date(2027, 1, 1), 28)


def test_repo_changelog_is_readable():
    assert _load("release_due").last_release((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
