"""Real process checks use only disposable children created in this test."""

import json
import os
import signal
import subprocess
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest
from framework_settings import applications, palette, workspace
from framework_settings.applications import Catalog, Scope, Tasks, discord_badge, rank
from framework_settings.local import DesktopState, Local


def entry(name, visible=True, wm=None):
    info = Mock()
    info.get_id.return_value = name + ".desktop"
    info.should_show.return_value = visible
    info.get_startup_wm_class.return_value = wm
    info.get_display_name.return_value = name
    info.get_icon.return_value = None
    return info


def window(number, pid=410):
    return workspace.Client(
        number, pid, "mpv", "Ephemeral title", "DP-1", "1", False, False, False, {}
    )


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"{",
        b'{"pins": null}',
        b'{"pins":[[]]}',
        b'{"matches":false}',
        b'{"matches":{"mpv":[]}}',
        b'{"pins":["bad\\u0000id"]}',
        b"x" * 131073,
    ],
)
def test_damaged_taskbar_keeps_defaults_and_open_windows(repo, raw):
    path = Local("taskbar").path
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_bytes(raw)
    catalog = Catalog([entry("kitty"), entry("mpv")])
    tasks = Tasks(catalog, DesktopState("taskbar"))
    tasks.update([window(7)])
    assert tasks.pins == ["kitty.desktop"]
    assert [row[3] for row in tasks.rows()] == ["closed", "open"]
    with pytest.raises(ValueError, match="taskbar.json"):
        tasks.change("mpv.desktop", "pin")
    assert tasks.pins == ["kitty.desktop"] and path.read_bytes() == raw
    path.write_text('{"pins":[]}')
    assert tasks.recover() and not tasks.pins
    assert tasks.recent("mpv.desktop").id == 7
    tasks.change("mpv.desktop", "pin")
    assert Local("taskbar").data["pins"] == ["mpv.desktop"]


def test_tasks_across_desktops_and_sessions(repo):
    catalog = Catalog(
        [
            entry("kitty"),
            entry("discord"),
            entry("mpv"),
            entry("hidden", False),
            entry("product", wm="Product-UI"),
            entry("jetbrains-webstorm"),
        ]
    )
    tasks = Tasks(catalog, DesktopState("taskbar"))
    assert catalog.identify("hidden") is None
    assert catalog.identify("product-UI") == "product.desktop"
    assert catalog.image("mpv.desktop") == "application-x-executable"
    assert tasks.pins == [
        "kitty.desktop",
        "discord.desktop",
        "jetbrains-webstorm.desktop",
    ]
    a = replace(window(1), active=True)
    b = replace(window(2), workspace="2", output="DP-2")
    tasks.update(
        [
            a,
            b,
            replace(window(3), identity="framework-main"),
            replace(window(4), identity="framework-floating"),
        ]
    )
    assert len(tasks.groups["kitty.desktop"]) == 2
    assert [row[3] for row in tasks.rows()] == ["open", "closed", "closed", "active"]
    tasks.change("mpv.desktop", "pin")
    tasks.change("mpv.desktop", "pin")
    tasks.change("mpv.desktop", "left")
    tasks.update([b])
    assert tasks.recent("mpv.desktop") == b
    assert list(tasks.rows())[2][3] == "open"
    tasks.update([])
    next_session = Tasks(catalog, DesktopState("taskbar"))
    assert next_session.pins == [
        "kitty.desktop",
        "discord.desktop",
        "mpv.desktop",
        "jetbrains-webstorm.desktop",
    ]
    assert "Ephemeral" not in next_session.state.path.read_text()
    assert next_session.state.path.stat().st_mode & 0o077 == 0
    assert all(row[3] == "closed" for row in next_session.rows())
    next_session.update([b])
    next_session.change("mpv.desktop", "unpin")
    assert next_session.groups["mpv.desktop"] == [b]
    next_session.update([])
    assert "mpv.desktop" not in next_session.groups
    with pytest.raises(ValueError):
        tasks.change("kitty.desktop", "left")


def test_targeting_never_switches_to_a_sibling(monkeypatch):
    a = window(7)
    b = replace(window(8), workspace="9")
    cmd = Mock()
    monkeypatch.setattr(workspace, "command", cmd)
    monkeypatch.setattr(workspace, "snapshot", lambda: [a, b])
    workspace.focus(b)
    cmd.assert_called_once_with(b, "focus")
    for item in (a, replace(b, pid=99), replace(b, identity="new")):
        with pytest.raises(ValueError):
            workspace.resolve(b, [item])
    with pytest.raises(ValueError):
        workspace.toggle_mode(a, "DP-1")
    monkeypatch.setattr(workspace, "snapshot", lambda: [replace(a, active=True)])
    with pytest.raises(ValueError):
        workspace.toggle_mode(a, "DP-2")
    workspace.toggle_mode(a, "DP-1")
    assert cmd.call_args.args[1] == "floating toggle"


def test_termination_rejects_reuse_sharing_and_denied_access(monkeypatch):
    target = window(1)
    monkeypatch.setattr(applications, "process", lambda _: ("10", "/bin/player"))
    with pytest.raises(ValueError):
        Scope.inspect([target], [target, window(2)])
    with pytest.raises(ValueError):
        Scope.inspect([replace(target, native=False)], [target])
    scope = Scope.inspect([target], [target])
    monkeypatch.setattr(workspace, "snapshot", lambda: [target])
    monkeypatch.setattr(os, "pidfd_open", lambda _: os.open(os.devnull, os.O_RDONLY))
    send = Mock(side_effect=PermissionError)
    monkeypatch.setattr(signal, "pidfd_send_signal", send)
    with pytest.raises(PermissionError):
        scope.send([target])
    send.reset_mock()
    monkeypatch.setattr(applications, "process", lambda _: ("11", "/bin/player"))
    with pytest.raises(ValueError):
        scope.send([target], True)
    monkeypatch.setattr(workspace, "snapshot", list)
    with pytest.raises(ValueError):
        scope.send([target])
    send.assert_not_called()


def test_only_confirmed_child_receives_term(monkeypatch):
    with (
        subprocess.Popen(["sleep", "15"]) as chosen,
        subprocess.Popen(["sleep", "15"]) as sibling,
    ):
        try:
            a, b = window(1, chosen.pid), window(2, sibling.pid)
            monkeypatch.setattr(workspace, "snapshot", lambda: [a, b])
            scope = Scope.inspect([a], [a, b])
            assert chosen.poll() is sibling.poll() is None
            assert scope.send([a])
            assert chosen.wait(timeout=2) == -signal.SIGTERM
            assert sibling.poll() is None
        finally:
            for proc in (chosen, sibling):
                if proc.poll() is None:
                    proc.terminate()


@pytest.mark.parametrize(
    ("count", "visible", "attention", "badge"),
    [
        (0, True, False, ""),
        (1, True, False, "1"),
        (9, True, False, "9"),
        (10, True, False, "9+"),
        (99, False, False, ""),
        (None, False, False, ""),
        (None, False, True, "•"),
        (True, True, False, ""),
    ],
)
def test_badges(count, visible, attention, badge):
    assert discord_badge(count, visible, attention) == badge


def test_search_rank_is_stable_and_inert():
    names = ["My École", "école", "ecole 42", "Ecole 42", "become"]
    assert sorted(
        names, key=lambda n: rank("ecole", n) if rank("ecole", n) is not None else 9
    ) == ["école", "ecole 42", "Ecole 42", "My École", "become"]
    assert rank("42 ECOLE", "École", "/home/name/42/it's $HOME") == 3
    assert rank("$(exit 1)", "école") is None


def test_palette_roles_migration_and_reset(session):
    folder = session.repo / "settings"
    initial = palette.colors(folder, "monochrome")
    for key in (
        "surface",
        "surfaceAlt",
        "text",
        "textMuted",
        "field",
        "accent",
        "line",
        "selection",
        "onAccent",
        "hover",
        "focus",
    ):
        assert len(set(palette.rgb(initial[key]))) == 1
    assert len({initial[f"ansi{i}"] for i in range(16)}) > 10
    for name in (*palette.presets(folder), *palette.LEGACY):
        values = session.schema.load(
            json.dumps({"version": 1, "values": {"appearance.paper": name}}).encode()
        )
        assert values["appearance.paper"] == name
        c = palette.colors(folder, name)
        assert palette.contrast(c["onAccent"], c["accent"]) >= 4.5
        assert palette.contrast(c["text"], c["surface"]) >= 4.5
    with pytest.raises(ValueError):
        session.edit({"appearance.text": "#GGFFGG"})
    session.edit(
        {
            "appearance.paper": "custom",
            "appearance.accent": "#ffeecc",
            "terminal.size": 15,
        }
    )
    saved = session.schema.load(session.schema.encode(session.values))
    colors = palette.colors(folder, "custom", saved)
    assert (
        colors["accent"] == "#FFEECC"
        and palette.contrast(colors["surface"], colors["focus"]) >= 3
    )
    with pytest.raises(ValueError, match="Text and Surface"):
        session.schema.validate(saved | {"appearance.text": "#F5F5F5"})
    assert Path(session.draft).exists() and session.values["terminal.size"] == 15


@pytest.mark.parametrize(
    "accent", ["#FFDD00", "#FFFFFF", "#87D7FF", "#FF55CC", "#292929"]
)
def test_light_accents_keep_text_and_focus_readable(accent):
    colors = palette.derive(accent, "#F5F5F5", "#212121")
    assert colors["accent"] == accent
    assert palette.contrast(colors["onAccent"], accent) >= 4.5
    backgrounds = [
        colors[k] for k in ("surface", "sidebar", "surfaceAlt", "selection", "field")
    ]
    backgrounds.append(palette.blend(colors["surface"], "#000000", 0.08))
    for bg in backgrounds:
        for key in ("accentText", "textMuted"):
            assert palette.contrast(colors[key], bg) >= 4.5
        assert palette.contrast(colors["focus"], bg) >= 3


def test_power_inhibition_and_lock_order(monkeypatch):
    from framework_settings import hardware

    held = []

    def query(*args):
        if "ListInhibitors" in args:
            return json.dumps({"data": [held]})
        if "swaylock.service" in args:
            return "loaded"
        return 's "yes"'

    monkeypatch.setattr(hardware, "query", query)
    monkeypatch.setattr(hardware, "sleep_info", lambda: ("", {}))
    command = Mock()
    monkeypatch.setattr(hardware, "run", command)
    assert set(hardware.unavailable_power()) == {"hibernate", "suspend-then-hibernate"}
    monkeypatch.setattr(
        hardware, "sleep_info", lambda: ("", {"suspend-then-hibernate": "ok"})
    )
    held.append(["sleep:shutdown", "fixture", "active", "block", 1000, 123])
    for key in (
        "suspend",
        "poweroff",
        "reboot",
        "hibernate",
        "suspend-then-hibernate",
        "other",
    ):
        with pytest.raises(ValueError):
            hardware.power_action(key)
    command.assert_not_called()
    held.clear()
    hardware.power_action("suspend-then-hibernate")
    assert [c.args for c in command.call_args_list] == [
        ("systemctl", "--user", "start", "swaylock.service"),
        ("systemctl", "--check-inhibitors=yes", "suspend-then-hibernate"),
    ]
    command.reset_mock()
    hardware.power_action("suspend")
    assert [c.args for c in command.call_args_list] == [
        ("systemctl", "--user", "start", "swaylock.service"),
        ("systemctl", "--check-inhibitors=yes", "suspend"),
    ]
    command.reset_mock()
    command.side_effect = RuntimeError("Could not lock")
    with pytest.raises(RuntimeError):
        hardware.power_action("suspend")
    assert command.call_count == 1


def test_counter_ignores_stale_owner_and_private_fields():
    counter = applications.DiscordCounter()
    counter.update(
        ":1.23", 42, {"count": 3, "count-visible": True, "message": "discard"}
    )
    assert counter.badge == "3" and "message" not in counter.props
    counter.update(":1.23", 42, {"count-visible": False})
    assert not counter.badge
    counter.update(":1.24", 44, {"count-visible": True})
    assert not counter.badge
    counter.update(":1.24", 44, {"count": 8})
    assert not counter.lost(":1.23") and counter.badge == "8"
    assert counter.lost(":1.24")
    counter.update(":1.24", 0, {"count": 5, "count-visible": True})
    assert not counter.badge and not counter.props


def test_urgency_is_not_an_unread_count_and_ide_ids_remain_distinct(repo):
    catalog = Catalog(
        [entry("jetbrains-goland"), entry("jetbrains-rustrover"), entry("discord")]
    )
    tasks = Tasks(catalog, DesktopState("taskbar"))
    a = replace(window(1), identity="GoLand", urgent=True)
    b = replace(window(2), identity="jetbrains-RustRover", native=False)
    tasks.update([a, b])
    badges = {key: badge for key, _, _, _, badge in tasks.rows()}
    assert badges == {
        "jetbrains-goland.desktop": "•",
        "jetbrains-rustrover.desktop": "",
        "discord.desktop": "",
    }
    tasks.update([replace(a, urgent=False), b])
    assert not any(badge for *_, badge in tasks.rows())
    assert catalog.identify("sun-awt-X11-XFramePeer") is None
