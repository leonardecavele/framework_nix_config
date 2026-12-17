"""Desktop state that must remain correct even when a compositor event is late."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from framework_settings import clock, workspace
from framework_settings.motion import Slide


@pytest.mark.parametrize(
    ("hour", "minute", "text"),
    [(0, 0, "12:00 AM"), (12, 0, "12:00 PM"), (13, 5, "1:05 PM"), (23, 59, "11:59 PM")],
)
def test_clock_is_independent_of_locale(hour, minute, text):
    local = datetime(2026, 12, 17, hour, minute)
    assert clock.face(local) == text + "\n17/12/2026"
    assert clock.until_minute(local) == 60000


def test_clock_rollover_and_zone():
    now = datetime(2026, 12, 31, 23, 59, 59, 999500, UTC)
    assert clock.until_minute(now) == 1
    assert clock.face(now + timedelta(milliseconds=1)) == "12:00 AM\n01/01/2027"
    assert (
        clock.face(now.astimezone(timezone(timedelta(hours=1))))
        == "12:59 AM\n01/01/2027"
    )


def test_reversing_launcher_from_exact_visible_position():
    slide = Slide()
    slide.to(True, 0)
    assert slide.advance(60000)
    first = slide.value
    slide.to(False, 60000)
    assert slide.advance(60000) and first == slide.value
    assert slide.advance(76000)
    second = slide.value
    assert 0 < second < first < 1
    slide.to(True, 76000)
    assert slide.advance(76000) and slide.value == second
    assert not slide.advance(500000) and slide.value == 1
    slide.to(False, 500000)
    assert slide.advance(654999)
    assert not slide.advance(655000) and slide.value == 0


def split(layout="splitv"):
    def node(i, x, y):
        return {
            "id": i,
            "pid": i + 100,
            "type": "con",
            "app_id": "firefox",
            "focused": i == 7,
            "name": "Same title",
            "nodes": [],
            "floating_nodes": [],
            "rect": {"x": x, "y": y, "width": 900, "height": 300 if i == 7 else 500},
        }

    space = {
        "name": "2",
        "type": "workspace",
        "layout": layout,
        "nodes": [node(7, 0, 0), node(3, 0, 300)],
        "floating_nodes": [dict(node(4, 110, 110), type="floating_con")],
    }
    return workspace.clients({"nodes": [{"name": "DP-1", "nodes": [space]}]})


def test_select_intact_split_and_reject_reused_or_moved_targets(monkeypatch):
    windows = split()
    first, second, floating = windows
    group = workspace.group_for(second, windows)
    assert group == (first, second)
    assert not workspace.group_for(floating, windows)
    assert not split("tabbed")[0].siblings
    assert not workspace.group_for(first, [first])
    command = Mock()
    monkeypatch.setattr(workspace, "command", command)
    monkeypatch.setattr(workspace, "snapshot", lambda: windows)
    workspace.select_window(second, group)
    command.assert_called_once_with(second, "focus")
    windows[0] = replace(first, workspace="3")
    with pytest.raises(ValueError):
        workspace.select_window(second, group)
    windows[1] = replace(second, pid=9999)
    with pytest.raises(ValueError):
        workspace.select_window(second, close=True)
    windows.pop(1)
    with pytest.raises(ValueError):
        workspace.select_window(second)
    command.assert_called_once()


def test_desktop_return_preserves_tiling_and_ignores_scratchpad(monkeypatch):
    edge = workspace.DesktopEdge()
    windows = split()
    original = windows[0]
    windows.insert(0, replace(original, id=22, workspace="__i3_scratch", hidden=True))
    spaces = [
        {"output": "DP-1", "visible": True, "focused": True, "num": 2, "name": "2"}
    ]
    commands = []

    def run(*args):
        if args[-1] == "get_workspaces":
            return json.dumps(spaces)
        commands.append(args[-1])

    monkeypatch.setattr(workspace.session, "run", run)
    monkeypatch.setattr(workspace, "snapshot", lambda: windows)
    edge.toggle("DP-1")
    spaces[0]["visible"] = False
    spaces.append(
        {"output": "DP-1", "visible": True, "focused": True, "num": 1, "name": "1"}
    )
    edge.toggle("DP-1")
    assert commands == [
        "workspace --no-auto-back-and-forth number 1",
        "[con_id=7] focus",
    ]
    assert edge.returns == {}


def test_nested_split_never_joins_unrelated_outer_windows():
    def leaf(i):
        return {"id": i, "app_id": "kitty", "nodes": []}

    nested = {"layout": "splitv", "nodes": [leaf(7), leaf(8)]}
    tree = {"layout": "splith", "nodes": [leaf(1), nested, leaf(4)]}
    assert workspace.tiled_groups(tree) == {7: (7, 8), 8: (7, 8)}
    assert workspace.tiled_groups(dict(tree, name="__i3_scratch")) == {}
