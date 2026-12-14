import io
import json
import stat
import tarfile
import zipfile
from pathlib import Path

import pytest
from framework_settings import bindings, resources
from framework_settings.storage import PREFERENCES, Session
from PIL import Image


def test_defaults_and_migration(session: Session) -> None:
    schema = session.schema
    assert not schema.issues(schema.defaults)
    assert session.values == schema.defaults
    assert session.values["desktop.lock"] == 10
    assert session.values["bootloader.theme"] == "minimal"
    assert session.values["bootloader.splash"] == "I use NixOS btw!!"
    assert {k.split(".")[0] for k in schema.fields} == set(schema.sections)
    old = b'{"version":0,"values":{"keybindings.sway.browser":"Super+o"}}'
    assert schema.load(old)["keybindings.sway.browser"] == ["Super+o"]
    for raw in (
        b"{}",
        b'{"version":2,"values":{}}',
        b'{"version":1,"values":{"ghost":true}}',
        b'{"version":1,"version":1,"values":{}}',
    ):
        with pytest.raises(ValueError):
            session.imported(raw)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("general.hostname", "unsafe\nhost"),
        ("general.keyboard", "us; exec command"),
        ("bootloader.theme", "../../anything"),
        ("bootloader.timeout", True),
        ("desktop.lock", 0),
        ("terminal.opacity", 1.01),
        ("applications.btop", 1),
        ("keybindings.sway.browser", ["b exec bad"]),
        ("keybindings.sway.lock", []),
        ("keybindings.zellij.unlock", []),
        ("keybindings.neovim.rename", ["<cmd>qa"]),
        ("keybindings.bash.files", ["Ctrl+c"]),
        ("keybindings.firefox.tab", ["Ctrl+f"]),
    ],
)
def test_bad_input(session: Session, key: str, value: object) -> None:
    with pytest.raises(ValueError):
        session.edit({key: value})
    assert session.values == session.saved


def test_save_draft_conflict_and_recovery(session: Session, tmp_path: Path) -> None:
    other = Session(session.repo)
    session.edit({"desktop.gaps": 7})
    assert session.draft.stat().st_mode & 0o777 == 0o600
    recovered = other.imported(session.draft.read_bytes())
    assert recovered["desktop.gaps"] == 7
    other.edit({"general.hostname": "station"})
    other.save()
    with pytest.raises(ValueError, match="changed"):
        session.save()
    assert session.draft.exists() and session.path.read_bytes() == other.raw
    destination = tmp_path / "export.json"
    session.export(destination)
    assert session.imported(destination.read_bytes()) == session.values
    with pytest.raises(FileExistsError):
        session.export(destination)
    session.edit(session.saved)
    assert not session.draft.exists()


def test_atomic_failure(session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    def failure(src: str, dst: Path) -> None:
        raise OSError("disk full")

    session.edit({"desktop.gaps": 4})
    monkeypatch.setattr("os.replace", failure)
    with pytest.raises(OSError):
        session.save()
    assert session.path.read_bytes() == session.raw and session.draft.exists()


def test_read_only_and_link_protection(repo: Path) -> None:
    readonly = Session(repo, True)
    with pytest.raises(ValueError):
        readonly.save()
    assert not readonly.state.exists()
    path = repo / PREFERENCES
    backup = path.with_suffix(".backup")
    path.rename(backup)
    path.symlink_to(backup)
    with pytest.raises(ValueError):
        Session(repo)
    assert backup.read_bytes() == readonly.raw


def test_reset_search_and_contexts(session: Session) -> None:
    schema = session.schema
    session.edit({"desktop.gaps": 8, "terminal.opacity": 0.4, "desktop.border": 4})
    assert len(session.reset("desktop.gaps")) == 1
    assert len(session.reset("desktop")) == 2
    assert len(session.reset()) == 3
    assert len(schema.select(session.values, modified=True)) == 3
    assert "neovim.gitHeight" not in schema.select(session.values, "neovim")
    assert schema.select(
        session.values, search="rename", app="neovim", category="LSP"
    ) == ["keybindings.neovim.rename"]
    assert schema.select(session.values, search="Super+m", app="sway") == [
        "keybindings.sway.player"
    ]
    assert schema.issues(session.values)[0].level == "warning"
    session.edit({"keybindings.sway.launcher": ["Super+M"]})
    with pytest.raises(ValueError, match="also used"):
        session.save()
    session.edit(session.reset())
    session.edit({"keybindings.neovim.rename": ["<C-Space>"]})
    warnings = schema.issues(session.values)
    assert (
        warnings and warnings[0].level == "warning" and "zellij" in warnings[0].message
    )
    session.edit({"keybindings.neovim.rename": ["<C-t>"]})
    assert not schema.issues(
        session.values
    )  # Firefox and Bash live in separate contexts.
    assert bindings.render("sway", "Shift+Super+g") == "$mod+Shift+g"
    assert bindings.render("zellij", "Ctrl+Space") == '"Ctrl Space"'
    assert bindings.recorded("neovim", "alt+1") == "<M-1>"
    assert bindings.render("bash", "Ctrl+y") == r"\C-y"


def test_local_resources(session: Session, tmp_path: Path) -> None:
    source = tmp_path / "custom.png"
    Image.new("RGB", (640, 400)).save(source)
    uid = resources.install(source, session.schema.local, "wallpaper")
    assert uid == resources.install(source, session.schema.local, "wallpaper")
    session.edit({"appearance.wallpaper": uid})
    source.write_bytes(b"not an image")
    session.save()
    with pytest.raises(ValueError):
        resources.install(source, session.schema.local, "wallpaper")
    output = tmp_path / "portable.json"
    session.export(output)
    assert not json.loads(output.read_text())["values"]
    (session.schema.local / uid / "wallpaper.png").write_bytes(b"invalid")
    with pytest.raises(ValueError, match="changed"):
        session.save()


def test_theme_import_does_not_run_scripts(session: Session, tmp_path: Path) -> None:
    source = tmp_path / "theme"
    source.mkdir()
    (source / "theme.txt").write_text(
        'desktop-image: "picture.png"\n+ boot_menu { height = 50% }\n'
    )
    (source / "install.sh").write_text(f"touch {tmp_path}/ran")
    with pytest.raises(ValueError, match="Missing"):
        resources.theme(source)
    Image.new("RGB", (100, 100)).save(source / "picture.png")
    archive = tmp_path / "theme.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for path in source.iterdir():
            z.write(path, "top/" + path.name)
    uid = resources.install(archive, session.schema.local, "theme")
    assert uid == resources.install(source, session.schema.local, "theme")
    assert not (tmp_path / "ran").exists()
    assert not (session.schema.local / uid / "install.sh").exists()
    (source / "escape").symlink_to(tmp_path)
    with pytest.raises(ValueError):
        resources.theme(source)


@pytest.mark.parametrize(
    "name", ["../danger", "/absolute", r"..\escape", "a/../../escape", "link"]
)
def test_unsafe_zip(tmp_path: Path, name: str) -> None:
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("theme.txt", "+ boot_menu {}")
        entry = zipfile.ZipInfo(name)
        if name == "link":
            entry.external_attr = stat.S_IFLNK << 16
        z.writestr(entry, "../target")
    with pytest.raises(ValueError):
        resources.theme(archive)


def test_unsafe_tar(tmp_path: Path) -> None:
    archive = tmp_path / "bad.tar.xz"
    with tarfile.open(archive, "w:xz") as z:
        entry = tarfile.TarInfo("theme.txt")
        entry.type = tarfile.LNKTYPE
        entry.linkname = "../../something"
        z.addfile(entry, io.BytesIO())
    with pytest.raises(ValueError):
        resources.theme(archive)


def test_schema_change_while_editing(session: Session) -> None:
    session.edit({"terminal.size": 15})
    schema = session.repo / "settings/schema.json"
    schema.write_bytes(schema.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="definitions changed"):
        session.save()
    assert session.draft.exists() and session.raw == session.path.read_bytes()


def test_theme_rejects_bad_statements_and_collisions() -> None:
    with pytest.raises(ValueError, match="Unsupported"):
        resources.check_theme({"theme.txt": b"+ boot_menu {}\nsource bad.cfg"})
    with pytest.raises(ValueError, match="collide"):
        resources.check_theme(
            {"theme.txt": b"+ boot_menu {}", "Name.png": b"x", "name.png": b"x"}
        )


def test_recording_preserves_modifiers() -> None:
    with pytest.raises(ValueError, match="Super"):
        bindings.recorded("neovim", "super+f6")
    assert bindings.recorded("neovim", "shift+f6") == "<S-F6>"
    assert bindings.recorded("neovim", "G") == "G"
    assert bindings.recorded("neovim", "ctrl+slash") == "<C-/>"
    assert bindings.recorded("neovim", "right_square_bracket") == "]"
    assert bindings.recorded("sway", "super+J") == "Super+Shift+j"
    with pytest.raises(ValueError):
        bindings.recorded("bash", "G")
    with pytest.raises(ValueError):
        bindings.normalize("zellij", "Ctrl+plus")
