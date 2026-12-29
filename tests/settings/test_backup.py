import json

import pytest
from framework_settings import backup as b
from framework_settings.backup_ui import Credentials
from framework_settings.daily import Daily
from framework_settings.local import Local
from textual.widgets import Input


def profile():
    return {
        "host": "192.168.4.3",
        "share": "Archives",
        "folder": "framework/demo",
        "user": "demo",
        "domain": "",
        "network": "wifi",
        "id": "a" * 64,
    }


@pytest.mark.parametrize(
    "bad",
    [
        {"host": "1.1.1.1"},
        {"folder": "../escape"},
        {"share": "x:y"},
        {"folder": "/"},
        {"folder": "x//y"},
    ],
)
def test_bad_destination(bad):
    with pytest.raises(ValueError):
        b.validate(profile() | bad)


def test_secrets_and_identity(monkeypatch):
    captured = []

    def invoke(args, env, source=b"", timeout=0):
        captured.append((args, source))
        if "obscure" in args:
            return b"temporary"
        return json.dumps({"id": "b" * 64}).encode()

    monkeypatch.setattr(b, "invoke", invoke)
    repo = b.Repository(profile(), "Dummy-Secret-001")
    with pytest.raises(RuntimeError, match="identity"):
        repo.action("Dummy-Key-002", "copy")
    assert len(captured) == 2
    for args, source in captured:
        assert b"Dummy-" in source
        assert "Dummy-" not in str(args)
    assert "Dummy-" not in str(repo.env)


def test_timer_waits_and_locks(repo, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(repo.parent / "run"))
    monkeypatch.setattr(
        b, "secret", lambda *args: pytest.fail("Unexpected keyring access")
    )
    state = Local("backup")
    state.data = profile() | {"success": int(b.time.time())}
    state.save()
    assert state.path.stat().st_mode & 0o777 == 0o600
    assert b.operate("copy", automatic=True) == ""
    monkeypatch.setattr(b, "network", lambda host: "another-network")
    with pytest.raises(RuntimeError, match="trusted"):
        b.operate("copy")
    assert Local("backup").data["success"] == state.data["success"]
    with b.locked(), pytest.raises(RuntimeError, match="already running"):
        b.operate("copy")


@pytest.mark.asyncio
async def test_secret_form(repo):
    app = Daily("accounts")
    async with app.run_test(size=(78, 25)) as pilot:
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, Credentials)
        field = app.screen.query_one("#password", Input)
        field.focus()
        await pilot.press("q", "h", "r", "j", "k", "l")
        assert field.password and field.value == "qhrjkl"
        await pilot.press("escape")
        assert not Local("backup").path.exists()


def test_error_sanitization():
    for text, code, expect in [
        (b"logon failed", 1, "credentials"),
        (b"disk full", 1, "quota"),
        (b"abc", 3, "Partial"),
        (b"EOF", 1, "interrupted"),
    ]:
        result = b.failure(text + b"Dummy-Secret", code)
        assert expect in result and "Dummy" not in result


def test_partial_backup_does_not_advance_the_timer(repo, monkeypatch):
    state = Local("backup")
    state.data = profile() | {"success": 123}
    state.save()
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(repo.parent / "run"))
    monkeypatch.setattr(b, "network", lambda host: "wifi")
    monkeypatch.setattr(b, "query", lambda *args: "inactive")
    monkeypatch.setattr(b, "secret", lambda kind: "Dummy-Secret")
    monkeypatch.setattr(b, "invoke", lambda *args: b"temporary")

    def fail(*args):
        raise RuntimeError(b.failure(b"Dummy-Secret", 3))

    monkeypatch.setattr(b.Repository, "action", fail)
    with pytest.raises(RuntimeError, match="Partial"):
        b.operate("copy", automatic=True)
    after = Local("backup")
    assert after.data["success"] == 123 and "Partial" in after.data["incident"]
    assert b"Dummy-Secret" not in after.path.read_bytes()


@pytest.fixture
def connected(repo, monkeypatch):
    state = Local("backup")
    state.data = profile() | {"success": 123}
    state.save()
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(repo.parent / "run"))
    monkeypatch.setattr(b, "network", lambda host: "wifi")
    monkeypatch.setattr(b, "query", lambda *args: "inactive")
    monkeypatch.setattr(b, "secret", lambda *args: "test")
    monkeypatch.setattr(b.Repository, "identity", lambda *args: "a" * 64)
    monkeypatch.setattr(b, "invoke", lambda *args: b"temporary")
    return state


@pytest.mark.asyncio
async def test_consultation_never_replaces_a_missing_source(connected):
    from unittest.mock import AsyncMock

    from framework_settings.backup_actions import handle

    source = b.folders(connected.data)[0]
    assert not source.exists()
    await handle(AsyncMock(), "coverage")
    assert not source.exists()
    with pytest.raises(ValueError, match="Missing"):
        b.operate("copy")
    assert Local("backup").data["success"] == 123


@pytest.mark.parametrize(
    "state", ["activating", "active", "deactivating", "failed", "Unavailable"]
)
def test_locked_or_unknown_session_must_not_open_keyring(connected, monkeypatch, state):
    monkeypatch.setattr(b, "query", lambda *args: state)
    monkeypatch.setattr(
        b, "secret", lambda *args: pytest.fail("unexpected secret access")
    )
    with pytest.raises(RuntimeError):
        b.operate("copy", automatic=True)


def test_tampered_backup_sources_rejected_before_copy(connected, monkeypatch):
    b.folders(connected.data)[0].mkdir()
    connected.data["extra"] = [str(b.Path.home().parent)]
    connected.save()
    monkeypatch.setattr(
        b.Repository, "restic", lambda *a, **kw: pytest.fail("unexpected transfer")
    )
    with pytest.raises(ValueError, match="source"):
        b.operate("copy")


@pytest.mark.asyncio
async def test_change_during_recovery_prompt_cannot_retarget_key(
    connected, monkeypatch
):
    from unittest.mock import AsyncMock

    from framework_settings.backup_actions import connect

    del connected.data["id"]
    connected.save()

    async def change(*args):
        revised = Local("backup")
        revised.data["folder"] = "other"
        revised.save()
        return {"password": "example"}

    panel = AsyncMock()
    panel.credentials.side_effect = change
    monkeypatch.setattr(
        b, "secret", lambda *args: pytest.fail("accessed another profile")
    )
    with pytest.raises(ValueError, match="changed"):
        await connect(panel, connected, False)


def test_retention_revalidates_current_snapshot_selection(connected, monkeypatch):
    def restic(self, key, cmd, *args, **kw):
        assert cmd == "forget" and "--dry-run" in args
        return json.dumps([{"remove": [{"id": "c" * 64}]}]).encode()

    monkeypatch.setattr(b.Repository, "restic", restic)
    with pytest.raises(ValueError, match="changed"):
        b.operate("forget", "b" * 64)


def test_retention_and_timer_success(connected, monkeypatch):
    snapshot = "d" * 64
    calls = []

    def restic(self, key, cmd, *args, **kw):
        calls.append((cmd, *args))
        if "--dry-run" in args:
            return json.dumps([{"remove": [{"id": snapshot}]}]).encode()
        return b""

    monkeypatch.setattr(b.Repository, "restic", restic)
    b.operate("forget", snapshot, reviewed=connected)
    assert "--dry-run" in calls[0] and calls[1] == ("forget", snapshot)
    b.folders(connected.data)[0].mkdir()
    connected.data["incident"] = "offline"
    connected.save()
    assert b.operate("copy", automatic=True) == "Backup completed"
    assert b.operate("copy", automatic=True) == ""
    assert len(calls) == 3 and calls[-1][0] == "backup"
    assert "incident" not in Local("backup").data
