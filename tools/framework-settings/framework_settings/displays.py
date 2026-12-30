"""Generate Kanshi profiles only from confirmed, connected Sway outputs."""

import asyncio
import fcntl
import json
import re
from contextlib import contextmanager

from .local import Local
from .model import Values
from .prompts import Prompts
from .session import query, run
from .storage import atomic, private

UNIT = "framework-output-restore"
Layout = dict[str, Values]


def mode(info: Values) -> str:
    return f"{int(info['width'])}x{int(info['height'])}@{info['refresh'] / 1000:.3f}Hz"


def connected() -> list[Values]:
    rows = json.loads(run("swaymsg", "-rt", "get_outputs"))
    if not rows or any(
        not re.fullmatch(r"[a-zA-Z0-9._-]+", row["name"]) for row in rows
    ):
        raise ValueError("Unrecognized display connectors")
    return rows


def current(outputs: list[Values]) -> Layout:
    result = {}
    for output in outputs:
        name = output["name"]
        rect = output["rect"]
        result[name] = {
            "on": output["active"],
            "mode": mode(output["current_mode"]) if output.get("current_mode") else "",
            "x": rect["x"],
            "y": rect["y"],
            "scale": output.get("scale") or 1,
        }
    if not any(item["on"] for item in result.values()):
        raise ValueError("No active display to restore")
    return result


def command(name: str, item: Values, kanshi: bool = False) -> str:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
        raise ValueError("Invalid connector")
    if not item["on"]:
        return f"output {name} disable"
    if not re.fullmatch(r"\d+x\d+@\d+[.]\d{3}Hz", item["mode"]):
        raise ValueError("Missing or invalid mode")
    x, y = int(item["x"]), int(item["y"])
    scale = float(item["scale"])
    if not 0.25 <= scale <= 8:
        raise ValueError("Unsupported scale")
    return f"output {name} enable mode {item['mode']} position {x}{',' if kanshi else ' '}{y} scale {scale}"


def apply(layout: Layout) -> None:
    if not any(item["on"] for item in layout.values()):
        raise ValueError("Keep at least one display active")
    for name in sorted(layout, key=lambda n: not layout[n]["on"]):
        run("swaymsg", "-q", command(name, layout[name]))


def config(profiles: dict[str, Layout]) -> bytes:
    blocks = []
    for index, key in enumerate(sorted(profiles, key=lambda k: -len(profiles[k]))):
        lines = [
            "    " + command(name, item, True) for name, item in profiles[key].items()
        ]
        blocks.extend([f"profile setup{index} {{", *lines, "}"])
    blocks.extend(["profile fallback {", "    output * enable", "}"])
    return ("\n".join(blocks) + "\n").encode()


def restore() -> None:
    try:
        layout = Local("display-rollback").data
        if set(layout) != {o["name"] for o in connected()}:
            raise ValueError("Outputs changed")
        apply(layout)
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, OverflowError):
        run("swaymsg", "-q", "output * enable")
    finally:
        query("systemctl", "--user", "start", "kanshi.service")


@contextmanager
def display_lock():
    # Serialize the short operations, never the user's confirmation dialog.
    path = private(Local("displays").path.parent) / "display.lock"
    with path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def timer_id() -> str:
    # A new preview reuses the unit name, even on exactly the same monitors.
    status = query(
        "systemctl", "--user", "show", UNIT + ".timer", "-p", "SubState,InvocationID"
    )
    match = re.search(r"(?m)^InvocationID=([0-9a-f]{32})$", status)
    if "SubState=waiting" in status.splitlines() and match:
        return match[1]
    return ""


@display_lock()
def preview(before: Layout, after: Layout) -> str:
    if current(connected()) != before:
        raise ValueError("Outputs changed. Reopen display settings.")
    if query("systemctl", "--user", "is-active", UNIT + ".timer") == "active":
        raise ValueError("Preview already running")
    saved = Local("display-rollback")
    saved.data = before
    saved.save()
    run(
        "systemd-run",
        "--user",
        "--collect",
        "--unit=" + UNIT,
        "--on-active=25s",
        "--timer-property=AccuracySec=1s",
        "/run/current-system/sw/bin/framework-settings",
        "--restore-displays",
    )
    token = timer_id()
    if not token:
        raise ValueError("Could not verify the display rollback timer")
    run("systemctl", "--user", "stop", "kanshi.service")
    apply(after)
    return token


@display_lock()
def cancel(token: str) -> None:
    if token and token == timer_id():
        run("systemctl", "--user", "stop", UNIT + ".timer")
        restore()


@display_lock()
def keep(layout: Layout, token: str) -> None:
    if not token or token != timer_id():
        raise ValueError("Preview expired. Preview the layout again.")
    observed = current(connected())
    # Disabled outputs lose their previous mode, position and scale in Sway.
    if observed.keys() != layout.keys() or any(
        observed[name] != item and (observed[name]["on"] or item["on"])
        for name, item in layout.items()
    ):
        raise ValueError(
            "Displays changed. Wait for automatic rollback, then preview again."
        )
    state = Local("displays")
    state.data[" ".join(sorted(layout))] = layout
    path = private(state.path.parent) / "kanshi.conf"
    previous = path.read_bytes() if path.exists() else None
    written = config(state.data)
    original = state.raw
    atomic(path, written, previous)
    try:
        run("systemctl", "--user", "restart", "kanshi.service")
        if token != timer_id():
            raise ValueError("Preview expired")
        state.save()
        run("systemctl", "--user", "stop", UNIT + ".timer")
    except (OSError, ValueError, RuntimeError):
        if state.raw != original:
            atomic(state.path, original or b"{}", state.raw)
        atomic(path, previous or config({}), written)
        query("systemctl", "--user", "restart", "kanshi.service")
        raise


async def configure(panel: Prompts) -> None:
    outputs = await asyncio.to_thread(connected)
    before = current(outputs)
    modes = {o["name"]: o["modes"] for o in outputs}
    options = {"all": "Desktop   /   extend all", "custom": "Adjust active screens"}
    options.update({name: "Only   /   " + name for name in before})
    choice = await panel.choose("Connected displays", options)
    if not choice:
        return
    layout = {name: dict(item) for name, item in before.items()}
    left = 0
    for name, item in layout.items():
        if choice != "custom":
            item["on"] = choice in ("all", name)
        if not item["on"]:
            continue
        if not item["mode"]:
            if not modes[name]:
                raise ValueError("No advertised modes for " + name)
            item["mode"] = mode(modes[name][0])
        if choice != "custom":
            item.update(x=left, y=0)
            left += round(int(item["mode"].split("x")[0]) / item["scale"])
    while True:
        items = {
            name: f"{name}   {v['mode']}   {v['x']},{v['y']}   scale {v['scale']}"
            for name, v in layout.items()
            if v["on"]
        }
        change = await panel.choose(
            "Arrange displays", {**items, "apply": "Preview   /   25 seconds"}
        )
        if not change:
            return
        if change == "apply":
            break
        row = layout[change]
        selection = await panel.choose(
            change,
            {
                "mode": "Resolution & refresh rate",
                "scale": "Scale",
                "position": "Position (x,y)",
            },
        )
        if selection == "mode":
            row["mode"] = (
                await panel.choose(change, {mode(m): mode(m) for m in modes[change]})
                or row["mode"]
            )
        elif selection == "scale":
            scale = await panel.choose(
                change, {str(v): str(v) for v in (1, 1.25, 1.5, 1.75, 2, 2.5, 3)}
            )
            if scale:
                row["scale"] = float(scale)
        elif selection == "position":
            value = await panel.review(
                change, "Logical position in pixels", "Set", f"{row['x']},{row['y']}"
            )
            if value:
                if not re.fullmatch(r"-?\d{1,5},-?\d{1,5}", value):
                    raise ValueError("Use x,y")
                row["x"], row["y"] = map(int, value.split(","))
    token = await asyncio.to_thread(preview, before, layout)
    if await panel.review(
        "Keep this layout?",
        "Automatic rollback after 25 seconds. Saving replaces the profile for these connectors only.",
        "Keep",
    ):
        await asyncio.to_thread(keep, layout, token)
    else:
        await asyncio.to_thread(cancel, token)
