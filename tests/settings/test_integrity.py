"""Regression tests for the boundaries between imports, the clone and the system."""

import json
import os
import zipfile
from pathlib import Path

import pytest
from framework_settings import resources
from framework_settings.operations import Operations
from framework_settings.storage import Session
from PIL import Image


def test_directory_import_rejects_external_hard_link(tmp_path: Path) -> None:
    photo = tmp_path / "personal.png"
    Image.new("RGB", (400, 200)).save(photo)
    source = tmp_path / "theme"
    source.mkdir()
    (source / "theme.txt").write_text("+ boot_menu {}\n")
    (source / "asset.png").hardlink_to(photo)
    with pytest.raises(ValueError, match="link"):
        resources.theme(source)
    with pytest.raises(ValueError, match="link"):
        resources.install(photo, tmp_path / "assets", "wallpaper")
    assert not (tmp_path / "assets").exists()


def test_resource_limits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data = tmp_path / "many.zip"
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
        for i in range(5):
            z.writestr(str(i), b"0" * 2048)
    monkeypatch.setattr(resources, "MAX_TOTAL", 8192)
    with pytest.raises(ValueError, match="size"):
        resources.contents(data)
    monkeypatch.setattr(resources, "MAX_FILES", 2)
    with pytest.raises(ValueError, match="size"):
        resources.contents(data)
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    with pytest.raises(ValueError, match="regular"):
        resources.regular(fifo)


def test_managed_assets_must_not_follow_parent_links(
    session: Session, tmp_path: Path
) -> None:
    other = tmp_path / "other"
    other.mkdir()
    session.schema.local.symlink_to(other)
    photo = tmp_path / "wall.png"
    Image.new("RGB", (400, 200)).save(photo)
    with pytest.raises(ValueError):
        resources.install(photo, session.schema.local, "wallpaper")
    assert not list(other.iterdir())


def test_unsafe_clone_cannot_start_system_operations(session: Session) -> None:
    ops = Operations(session, lambda: pytest.fail("sudo requested"))
    session.repo.chmod(0o777)
    with pytest.raises(ValueError, match="writable"):
        ops.run("rollback")


def test_saved_file_replaced_by_hard_link(session: Session, tmp_path: Path) -> None:
    session.edit({"desktop.gaps": 8})
    copy = tmp_path / "other"
    copy.hardlink_to(session.path)
    with pytest.raises(ValueError, match="link"):
        session.save()
    assert session.draft.exists() and copy.read_bytes() == session.raw


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"{",
        b'{"version":1,"values":{},"values":{}}',
        b'{"version":2,"values":{}}',
        b'{"version":1,"values":[]}',
    ],
)
def test_corrupt_preferences_and_manual_recovery(repo: Path, data: bytes) -> None:
    path = repo / "settings/preferences.json"
    original = path.read_bytes()
    path.write_bytes(data)
    with pytest.raises(ValueError):
        Session(repo)
    assert path.read_bytes() == data
    path.write_bytes(original)
    assert Session(repo).saved["general.hostname"] == "framework"


def test_recovery_after_two_open_writers(repo: Path) -> None:
    one, two = Session(repo), Session(repo)
    one.edit({"desktop.gaps": 7})
    two.edit({"desktop.gaps": 5})
    path = one.path
    raw = json.dumps({"version": 1, "values": {"desktop.gaps": 3}})
    path.write_text(raw)
    for writer in (one, two):
        with pytest.raises(ValueError, match="changed"):
            writer.save()
        assert writer.draft.exists() and path.read_text() == raw
    fresh = Session(repo)
    assert len(fresh.drafts()) == 2 and fresh.saved["desktop.gaps"] == 3
