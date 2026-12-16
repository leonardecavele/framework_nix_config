"""Control PipeWire's Pulse server. Never start a second audio daemon."""

import json

from .session import run

KINDS = {"sink": "sinks", "source": "sources", "sink-input": "sink-inputs"}


def devices(quick=False, unavailable=None):
    data = []
    for kind, group in KINDS.items():
        try:
            default = (
                run("pactl", "get-default-" + kind) if kind != "sink-input" else None
            )
            items = json.loads(run("pactl", "--format=json", "list", group))
        except (RuntimeError, ValueError):
            if unavailable is None:
                raise
            unavailable.append(group)
            continue
        for item in items:
            if kind == "source" and item.get("name", "").endswith(".monitor"):
                continue
            active = not default or item.get("name") == default
            if quick and not active:
                continue
            props = item.get("properties", {})
            name = (
                item.get("description")
                or props.get("application.name")
                or "Playback stream"
            )
            levels = [
                int(c["value_percent"].rstrip("%"))
                for c in item.get("volume", {}).values()
            ]
            if levels:
                data.append(
                    (kind, int(item["index"]), name, max(levels), item["mute"], active)
                )
        if quick:
            break
    return data


def set_device(kind: str, index: int, action: str, value: int = 0):
    if kind not in KINDS or index < 0:
        raise ValueError("Invalid audio target")
    if action == "default" and kind != "sink-input":
        run("pactl", "set-default-" + kind, str(index))
    elif action == "volume":
        run(
            "pactl",
            "set-" + kind + "-volume",
            str(index),
            f"{max(0, min(value, 100))}%",
        )
    elif action == "mute":
        run("pactl", "set-" + kind + "-mute", str(index), "toggle")
    else:
        raise ValueError("Invalid sound action")
