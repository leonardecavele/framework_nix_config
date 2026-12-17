"""Read the Sway tree once per change. Use container IDs, never titles, for commands."""

import json
import os
import re
from dataclasses import dataclass
from typing import Any

from . import session

PANEL = "framework-panel"
Rect = dict[str, int]


@dataclass(frozen=True)
class Client:
    id: int
    pid: int
    identity: str
    title: str
    output: str
    workspace: str
    active: bool
    floating: bool
    hidden: bool
    rect: Rect
    native: bool = True

    @property
    def target(self):
        return self.id, self.pid, self.identity


def clients(tree: dict[str, Any]) -> list[Client]:
    found = []
    for output in tree["nodes"]:
        for space in output.get("nodes", []):
            if space.get("type") != "workspace":
                continue
            for node in session.windows(space):
                props = node.get("window_properties") or {}
                identity = (
                    node.get("app_id") or props.get("class") or props.get("instance")
                )
                if not identity or node.get("type") not in ("con", "floating_con"):
                    continue
                found.append(
                    Client(
                        node["id"],
                        node.get("pid") or 0,
                        identity,
                        node.get("name") or "",
                        output["name"],
                        space["name"],
                        node["focused"],
                        node.get("type") == "floating_con",
                        space["name"] == "__i3_scratch",
                        node["rect"],
                        bool(node.get("app_id")) and node.get("shell") == "xdg_shell",
                    )
                )
    return found


def snapshot():
    return clients(json.loads(session.run("swaymsg", "-rt", "get_tree")))


def resolve(target: Client, items: list[Client]) -> Client:
    for item in items:
        if item.target == target.target:
            return item
    raise ValueError("This window has closed or changed. Open the menu again.")


def command(client: Client, action: str) -> None:
    session.run("swaymsg", "-q", f"[con_id={client.id}] {action}")


def focus(client: Client) -> None:
    live = resolve(client, snapshot())
    command(live, "scratchpad show, focus" if live.hidden else "focus")


def toggle_mode(target: Client, output: str):
    live = resolve(target, snapshot())
    if not live.active or live.identity == PANEL or live.output != output:
        raise ValueError("The focused window changed")
    command(live, "floating toggle")


def workarea(output: str = "") -> tuple[str, Rect]:
    spaces = json.loads(session.run("swaymsg", "-rt", "get_workspaces"))
    for space in spaces:
        if space["visible"] and space["output"] == output:
            if not space["focused"] and re.fullmatch(r"[a-zA-Z0-9._-]+", output):
                session.run("swaymsg", "-q", "focus output " + output)
            return output, space["rect"]
    space = next(w for w in spaces if w["focused"])
    return space["output"], space["rect"]


def position(area: Rect, panel: Rect, anchor: str, center: int) -> tuple[int, int]:
    width = area["width"] - panel["width"]
    height = area["height"] - panel["height"]
    x = width // 2
    if anchor == "quick":
        x = width - 14
    elif center > 0:
        x = min(width - 6, center - panel["width"] // 2)
    return max(0, x), max(0, height - (8 if anchor == "context" else 12))


def anchor(panel: Client, area: Rect, role: str, center: int):
    if panel.identity == PANEL and panel.pid == os.getpid():
        x, y = position(area, panel.rect, role, center)
        command(panel, f"move position {x} px {y} px")


def clamp(area: Rect, rect: Rect) -> str:
    """Keep deliberate placement, including the size, if it still fits."""
    w, h = min(area["width"], rect["width"]), min(area["height"], rect["height"])
    x = min(max(area["x"], rect["x"]), area["x"] + area["width"] - w)
    y = min(max(area["y"], rect["y"]), area["y"] + area["height"] - h)
    if (x, y, w, h) == (rect["x"], rect["y"], rect["width"], rect["height"]):
        return ""
    return (
        f"resize set width {w} px height {h} px, move absolute position {x} px {y} px"
    )


def fit_windows():
    tree = json.loads(session.run("swaymsg", "-rt", "get_tree"))
    areas = {
        s["name"]: s["rect"]
        for s in session.windows(tree)
        if s.get("type") == "workspace"
    }
    for win in clients(tree):
        if win.floating and not win.hidden and win.identity != PANEL:
            action = clamp(areas[win.workspace], win.rect)
            if action:
                command(win, action)
