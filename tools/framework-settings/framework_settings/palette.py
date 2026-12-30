"""Resolve one local, validated palette for native templates and Textual."""

import json
import os
import re
from pathlib import Path
from typing import Any

Values = dict[str, Any]

PALETTE = Path(os.environ.get("FRAMEWORK_PALETTE", "/etc/framework/palette.json"))


ROLES = ("accent", "surface", "text")
LEGACY = ("white", "latte", "mars-express")


def presets(directory):
    return json.loads((directory / "palettes/interface.json").read_text())


def rgb(value):
    if not isinstance(value, str) or not re.fullmatch("#[0-9a-fA-F]{6}", value):
        raise ValueError("Use #RRGGBB for each color.")
    return bytes.fromhex(value[1:])


def blend(a, b, fraction):
    return (
        "#"
        + bytes(
            round(x + (y - x) * fraction) for x, y in zip(rgb(a), rgb(b), strict=True)
        )
        .hex()
        .upper()
    )


def contrast(a, b):
    def luminance(value):
        def linear(x):
            return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

        return (
            sum(
                linear(x / 255) * y
                for x, y in zip(rgb(value), (0.2126, 0.7152, 0.0722), strict=True)
            )
            + 0.05
        )

    x, y = luminance(a), luminance(b)
    return max(x, y) / min(x, y)


def derive(accent, surface, text):
    rgb(accent)
    if (
        contrast(text, "#000000") >= contrast(surface, "#000000")
        or contrast(text, surface) < 4.5
        or contrast(text, blend(surface, "#000000", 0.12)) < 4.5
    ):
        raise ValueError(
            "Text and Surface need 4.5:1 contrast, including over a dark background."
        )

    ink = max(("#FFFFFF", "#000000"), key=lambda c: contrast(c, accent))
    selected = blend(surface, accent, 0.14)
    if contrast(selected, text) < 4.5:
        selected = surface
    # Text can sit on the selection, on a sidebar or directly on GTK's
    # translucent panel over a dark wallpaper. Keep the chosen fill intact.
    backgrounds = (surface, selected, blend(surface, "#000000", 0.08))

    def shade(start, ratio):
        for i in range(11):
            candidate = blend(start, text, i / 10)
            if all(contrast(candidate, bg) >= ratio for bg in backgrounds):
                return candidate
        return text

    return {
        "accent": accent,
        "accentText": shade(accent, 4.5),
        "surface": surface,
        "text": text,
        "field": blend(surface, "#FFFFFF", 0.69),
        "sidebar": blend(surface, text, 0.064),
        "surfaceAlt": blend(surface, text, 0.044),
        "selection": selected,
        "hover": selected,
        "textMuted": shade(surface, 4.5),
        "disabled": shade(surface, 4.5),
        "line": blend(surface, text, 0.30),
        "onAccent": ink,
        "focus": shade(accent, 3),
    }


def colors(directory: Path, paper: str, prefs: Values | None = None) -> dict[str, str]:
    raw = json.loads((directory / "palettes/mars-express.json").read_text())
    ansi = raw.pop("ansi")
    roles = {key: raw.get(value, value) for key, value in raw.items()}
    for value in roles.values():
        rgb(value)
    if paper in ("white", "latte"):
        roles["surface"] = roles[paper]
    roles["accentText"] = roles["accent"]
    if paper not in LEGACY:
        base = (
            {key: (prefs or {})["appearance." + key].upper() for key in ROLES}
            if paper == "custom"
            else presets(directory)[paper]
        )
        roles.update(derive(**base))
        # Preserve semantic green independently of the desktop accent.
        ansi[2] = "success"
    if len(ansi) != 16:
        raise ValueError("Invalid ANSI palette")
    roles.update({f"ansi{i}": roles[key] for i, key in enumerate(ansi)})
    return roles


def tokens(palette: dict[str, str], prefs: Values) -> Values:
    result: Values = {}
    for key, value in palette.items():
        rgb = [str(n) for n in bytes.fromhex(value[1:])]
        result["color." + key] = value
        result["rgb." + key] = ", ".join(rgb)
        result["kdl." + key] = " ".join(rgb)
    height = prefs["appearance.barHeight"]
    result["taskHeight"] = min(42, height - 4)
    result["motion"] = "on" if prefs["appearance.motion"] else "off"
    result["hoverMs"] = 115 if prefs["appearance.motion"] else 0
    result["pixels"] = round(prefs["appearance.size"] * 4 / 3)
    result["small"] = max(10, result["pixels"] - 2)
    result["floatAlpha"] = max(
        prefs["terminal.floatOpacity"], 0.96 if prefs["terminal.dense"] else 0
    )
    return result


def current() -> dict[str, str]:
    if PALETTE.exists():
        loaded = json.loads(PALETTE.read_text())
        loaded.setdefault("accentText", loaded["accent"])
        return loaded
    return colors(Path(__file__).resolve().parents[3] / "settings", "monochrome")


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
    *("appearance." + role for role in ROLES),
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
    "appearance.motion",
)


def visual_defaults(defaults: Values, values: Values) -> Values:
    return {k: defaults[k] for k in VISUAL if values[k] != defaults[k]}
