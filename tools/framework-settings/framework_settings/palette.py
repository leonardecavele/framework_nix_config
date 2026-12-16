"""Resolve one local, validated palette for native templates and Textual."""

import json
import os
import re
from pathlib import Path

from .model import Values

PALETTE = Path(os.environ.get("FRAMEWORK_PALETTE", "/etc/framework/palette.json"))


def colors(directory: Path, paper: str) -> dict[str, str]:
    name = "mars-express" if paper in ("white", "latte") else paper
    raw = json.loads((directory / "palettes" / f"{name}.json").read_text())
    ansi = raw.pop("ansi")
    roles = {key: raw.get(value, value) for key, value in raw.items()}
    if len(ansi) != 16 or not all(
        re.fullmatch("#[0-9a-fA-F]{6}", color) for color in roles.values()
    ):
        raise ValueError("Invalid palette or ANSI colors")
    if name != paper:
        roles["surface"] = roles[paper]
    roles.update({f"ansi{i}": roles[key] for i, key in enumerate(ansi)})
    return roles


def tokens(palette: dict[str, str], prefs: Values) -> Values:
    result: Values = {}
    for key, value in palette.items():
        rgb = [str(n) for n in bytes.fromhex(value[1:])]
        result["color." + key] = value
        result["rgb." + key] = ", ".join(rgb)
        result["kdl." + key] = " ".join(rgb)
    result["pixels"] = round(prefs["appearance.size"] * 4 / 3)
    result["small"] = max(10, result["pixels"] - 2)
    result["floatAlpha"] = max(
        prefs["terminal.floatOpacity"], 0.96 if prefs["terminal.dense"] else 0
    )
    return result


def current() -> dict[str, str]:
    if PALETTE.exists():
        return json.loads(PALETTE.read_text())
    return colors(Path(__file__).resolve().parents[3] / "settings", "mars-express")


def textual_colors() -> dict[str, str]:
    c = current()
    return dict(
        c,
        ink=c["text"],
        primary=c["accent"],
        paper=c["surface"],
        band=c["selection"],
        soft=c["surfaceAlt"],
    )


VISUAL = (
    "appearance.wallpaper",
    "appearance.paper",
    "appearance.size",
    "appearance.font",
    "terminal.size",
    "terminal.opacity",
    "terminal.floatOpacity",
    "terminal.dense",
    "terminal.floatWidth",
    "terminal.floatHeight",
    "appearance.bar",
    "appearance.barHeight",
)


def visual_defaults(defaults: Values, values: Values) -> Values:
    return {k: defaults[k] for k in VISUAL if values[k] != defaults[k]}
