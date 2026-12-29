import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from framework_settings import audio, cli, desktop, palette, render
from framework_settings.storage import Session

ROOT = Path(__file__).resolve().parents[2]


def test_accent_and_old_preferences(repo, tmp_path):
    inputs = tmp_path / "templates"
    directory = repo / "settings"
    paths = [
        "kitty/kitty.conf",
        "kitty/floating.conf",
        "zellij/config.kdl",
        "sway/config",
        "wofi/style.css",
        "mako/config",
        "waybar/config.json",
        "waybar/style.css",
        "icons/Settings.svg",
    ]
    for path in paths:
        (inputs / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "config" / path, inputs / path)
    shutil.copyfile(
        ROOT / "tools/framework-settings/framework_settings/desktop.css",
        inputs / "desktop.css",
    )
    file = directory / "palettes/mars-express.json"
    values = json.loads(file.read_text())
    values["accent"] = "#135724"
    file.write_text(json.dumps(values))
    previous = {
        "appearance.paper": "latte",
        "terminal.size": 12,
        "terminal.opacity": 0.92,
        "appearance.size": 10,
        "general.hostname": "example",
        "applications.feishin": False,
    }
    (directory / "preferences.json").write_text(
        json.dumps({"version": 1, "values": previous})
    )
    dest = tmp_path / "rendered"
    render.generate(directory, inputs, dest, {})
    settings = json.loads((dest / "settings.json").read_text())["values"]
    assert previous.items() <= settings.items()
    assert json.loads((dest / "palette.json").read_text())["surface"] == "#eff1f5"
    for path in (
        "kitty/kitty.conf",
        "sway/config",
        "wofi/style.css",
        "mako/config",
        "waybar/style.css",
        "desktop.css",
    ):
        assert "#135724" in (dest / path).read_text(), path
    assert "19 87 36" in (dest / "zellij/config.kdl").read_text()
    assert "sway/window#music" not in (dest / "waybar/config.json").read_text()
    assert "font_size 12" in (dest / "kitty/kitty.conf").read_text()
    s = Session(repo)
    diff = palette.visual_defaults(s.schema.defaults, s.values)
    assert diff == {
        "appearance.paper": "monochrome",
        "terminal.size": 18,
        "terminal.opacity": 0.78,
        "appearance.size": 13,
    }
    assert s.saved == settings


def test_requests_during_desktop_startup(monkeypatch):
    monkeypatch.setattr(desktop.os, "geteuid", lambda: 1000)
    monkeypatch.delenv("FRAMEWORK_LAYER_SHELL", raising=False)
    gio, primary = Mock(), Mock()
    app = gio.Application.return_value
    app.get_is_remote.return_value = False
    action = gio.SimpleAction.new.return_value

    def show(*args):
        activate = action.connect.call_args.args[1]
        activate(action, SimpleNamespace(unpack=lambda: list(args)))

    app.register.side_effect = lambda _: show("menu")

    def start(*_):
        show("projects", "--read-only")
        show("desktop")
        return primary

    monkeypatch.setitem(
        sys.modules,
        "framework_settings.gtk_window",
        SimpleNamespace(Gio=gio, GLib=Mock()),
    )
    monkeypatch.setitem(
        sys.modules, "framework_settings.gtk_desktop", SimpleNamespace(Desktop=start)
    )
    desktop.open_window(False, ["--page", "desktop"], None)
    primary.dispatch.assert_called_once_with(["projects", "--read-only"])
    show("settings")
    primary.dispatch.assert_called_with(["settings"])


def test_desktop_dispatch(monkeypatch, repo):
    seen = []
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-1")
    monkeypatch.delenv("NVIM", raising=False)
    monkeypatch.setenv("FRAMEWORK_SETTINGS_REPO", str(repo))
    monkeypatch.setattr(
        desktop, "open_window", lambda config, args, _: seen.append((config, args))
    )
    from framework_settings import daily, ui

    monkeypatch.setattr(daily.Daily, "run", lambda _: seen.append("daily"))
    monkeypatch.setattr(ui.Settings, "run", lambda _: seen.append("config"))
    for args in (
        [],
        ["--config"],
        ["--gui", "--page", "quick"],
        ["--page", "quick"],
        ["--tui"],
        ["--config", "--section", "appearance"],
        ["--config", "--gui", "--embedded"],
    ):
        monkeypatch.setattr(sys, "argv", ["test", *args])
        cli.main()
    monkeypatch.delenv("WAYLAND_DISPLAY")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.setattr(sys, "argv", ["test"])
    cli.main()
    assert seen == [
        (False, []),
        (True, []),
        (False, ["--page", "quick"]),
        "daily",
        "daily",
        "config",
        "config",
        "daily",
    ]
    assert "framework_settings.gtk_window" not in sys.modules


@pytest.mark.parametrize(
    "args", [[], ["--repo", "trusted clone"], ["--repo=trusted clone"]]
)
def test_gui_request_keeps_callers_clone_and_embedding(monkeypatch, repo, args):
    monkeypatch.chdir(repo.parent)
    monkeypatch.setenv("FRAMEWORK_SETTINGS_REPO", "absent" if args else repo.name)
    monkeypatch.setenv("NVIM", "/tmp/editor.sock")
    page, *options = desktop.request(True, [*args, "--read-only"])
    # GApplication delivers the request to an already running desktop process.
    monkeypatch.chdir(repo)
    monkeypatch.delenv("FRAMEWORK_SETTINGS_REPO")
    monkeypatch.delenv("NVIM")
    session, _, _, embedded = cli.parse(options, graphical=True)
    assert page == "config" and session.repo == repo
    assert session.readonly and embedded


def test_mixer(monkeypatch):
    commands = []

    def pactl(*cmd):
        commands.append(cmd)
        if cmd[1].startswith("get-default-"):
            return "speaker"
        ports = {
            "sinks": ["speaker", "headset"],
            "sources": ["speaker.monitor", "mic"],
            "sink-inputs": ["player"],
        }[cmd[-1]]
        return json.dumps(
            [
                {
                    "name": name,
                    "index": i,
                    "description": name,
                    "volume": {"front-left": {"value_percent": "24%"}},
                    "mute": False,
                }
                for i, name in enumerate(ports)
            ]
        )

    monkeypatch.setattr(audio, "run", pactl)
    assert [r[2] for r in audio.devices()] == ["speaker", "headset", "mic", "player"]
    assert audio.devices(quick=True) == [("sink", 0, "speaker", 24, False, True)]

    def missing_input(*cmd):
        if cmd[-1] == "get-default-source":
            raise RuntimeError("No input")
        return pactl(*cmd)

    monkeypatch.setattr(audio, "run", missing_input)
    missing = []
    assert [r[2] for r in audio.devices(False, missing)] == [
        "speaker",
        "headset",
        "player",
    ]
    assert missing == ["sources"]
    monkeypatch.setattr(audio, "run", lambda *cmd: commands.append(cmd))
    audio.set_device("sink-input", 5, "volume", 140)
    audio.set_device("sink", 1, "volume", -10)
    audio.set_device("source", 2, "default")
    assert commands[-3:] == [
        ("pactl", "set-sink-input-volume", "5", "100%"),
        ("pactl", "set-sink-volume", "1", "0%"),
        ("pactl", "set-default-source", "2"),
    ]
    with pytest.raises(ValueError):
        audio.set_device("sink-input", 1, "default")


def test_panel_position_and_output_resize():
    from framework_settings.workspace import clamp, position

    area = {"x": 1440, "y": 0, "width": 900, "height": 654}
    assert position(area, {"width": 485, "height": 465}, "quick", 0) == (401, 177)
    assert position(area, {"width": 300, "height": 178}, "context", 892) == (594, 468)
    assert not clamp(area, {"x": 1500, "y": 42, "width": 680, "height": 300})
    assert clamp(area, {"x": 1520, "y": 670, "width": 1000, "height": 300}).endswith(
        "1440 px 354 px"
    )
