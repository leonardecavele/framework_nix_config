"""Translate the supported key vocabulary and compare overlapping input contexts."""

import re
from collections.abc import Iterator
from typing import Any

MODS = ("Super", "Ctrl", "Alt", "Shift")
NAMED = ("Return", "Escape", "Tab", "Space", "BackSpace", "Up", "Down", "Left", "Right")
MEDIA = (
    "AudioPlay",
    "AudioPause",
    "AudioPrev",
    "AudioNext",
    "AudioRaiseVolume",
    "AudioLowerVolume",
    "AudioMute",
    "AudioMicMute",
    "MonBrightnessUp",
    "MonBrightnessDown",
)
ALIASES = {
    "enter": "Return",
    "cr": "Return",
    "bs": "BackSpace",
    "esc": "Escape",
    "slash": "/",
    "left_square_bracket": "[",
    "right_square_bracket": "]",
    "bracketleft": "[",
    "bracketright": "]",
    "minus": "-",
    "plus": "+",
}
VIM_MOD = {"C": "Ctrl", "M": "Alt", "S": "Shift"}
VIM_KEY = {"Return": "CR", "Escape": "Esc", "BackSpace": "BS"}
FKEY = re.compile(r"F(?:[1-9]|1[0-2])", re.IGNORECASE)


def chord(key: str) -> str:
    if key in ("+", "-", "[", "]", "/"):
        return key
    *prefix, char = key.split("+")
    mods = [p.title() for p in prefix]
    if len(set(mods)) != len(mods) or set(mods) - set(MODS):
        raise ValueError(f"Unknown or repeated modifier in {key!r}")
    options = NAMED + ("Print",) + tuple("XF86" + name for name in MEDIA)
    base = ALIASES.get(
        char.lower(), next((v for v in options if v.lower() == char.lower()), "")
    )
    if FKEY.fullmatch(char):
        base = char.upper()
    if re.fullmatch("[a-zA-Z0-9]", char) or char in ("[", "]", "/"):
        base = char.lower()
    if not base or (mods and base == "+"):
        raise ValueError(f"Unsupported key {key!r}")
    return "+".join([m for m in MODS if m in mods] + [base])


def normalize(app: str, key: str) -> str:
    """Canonical comparison form. Vim sequences are case-sensitive."""
    if app == "neovim":
        if key in ("+", "-", "/"):
            return key
        if re.fullmatch(r"(?:<leader>)?[a-zA-Z0-9?[\]]{1,5}", key):
            if key.startswith("<leader>"):
                return "Space " + key[8:]
            if len(key) > 1:
                return key
            return ("Shift+" if key.isupper() else "") + key.lower()
        m = re.fullmatch(r"<((?:[CMS]-)*)([A-Za-z0-9/]+)>", key)
        if not m or (not m[1] and len(m[2]) == 1):
            raise ValueError("Use Vim notation such as <leader>ff, gd or <M-1>")
        key = "+".join([VIM_MOD[c] for c in m[1][::2]] + [m[2]])
    result = chord(key)
    *mods, base = result.split("+")
    if result == "+":
        mods, base = [], "+"
    if app == "bash" and not re.fullmatch("(Ctrl|Alt)\\+[a-z]", result):
        raise ValueError("Use Ctrl+letter or Alt+letter for Readline")
    if app == "bash" and result in (
        "Ctrl+c",
        "Ctrl+z",
        "Ctrl+d",
        "Ctrl+s",
        "Ctrl+q",
        "Ctrl+m",
        "Ctrl+j",
    ):
        raise ValueError("Terminal control or recovery key")
    if app == "sway" and (base in ("+", "-", "/", "") or base == "Space" and not mods):
        raise ValueError("Use a named desktop key, letter or digit")
    if app != "sway" and (base.startswith("XF86") or base == "Print"):
        raise ValueError("Use Sway for hardware keys")
    if app in ("neovim", "zellij") and "Super" in mods:
        raise ValueError("Super is handled outside the terminal")
    if app == "kitty" and (not mods or base in ("[", "]", "/")):
        raise ValueError("Use a modified Kitty key")
    if app == "zellij" and (
        len(mods) > 1 or "Shift" in mods or base in ("BackSpace", "/")
    ):
        raise ValueError("Use a single key with optional Ctrl or Alt")
    return result


def recorded(app: str, event: str) -> str:
    # Textual sends a printable capital as "G", without an explicit shift prefix.
    *prefix, char = event.split("+")
    if re.fullmatch("[A-Z]", char) and "shift" not in prefix:
        prefix.append("shift")
    key = chord("+".join([*prefix, char]))
    if app == "neovim":
        if key == "+":
            return key
        *mods, base = key.split("+")
        if "Super" in mods:
            raise ValueError("Super is handled outside the terminal")
        if not mods and len(base) == 1:
            return base
        if mods == ["Shift"] and base.isalpha() and len(base) == 1:
            return base.upper()
        prefix = "".join(k + "-" for k, v in VIM_MOD.items() if v in mods)
        key = "<" + prefix + VIM_KEY.get(base, base) + ">"
    normalize(app, key)
    return key


def render(app: str, key: str) -> str:
    name = normalize(app, key)
    if app == "sway":
        return (
            name.replace("Super+", "$mod+")
            .replace("Alt+", "Mod1+")
            .replace("[", "bracketleft")
            .replace("]", "bracketright")
            .replace("+Space", "+space")
        )
    if app == "zellij":
        return (
            '"'
            + (
                name
                if name == "+"
                else name.replace("+", " ")
                .replace("Escape", "Esc")
                .replace("Return", "Enter")
            )
            + '"'
        )
    if app == "bash":
        return name.replace("Ctrl+", r"\C-").replace("Alt+", r"\e")
    if app == "kitty":
        return name.lower().replace("return", "enter")
    return key


def conflicts(
    fields: dict[str, Any], values: dict[str, Any]
) -> Iterator[tuple[str, str, str]]:
    seen: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for name, spec in fields.items():
        if spec["type"] != "binding" or any(
            values[k] != v for k, v in spec.get("when", {}).items()
        ):
            continue
        app = spec["app"]
        for raw in values[name]:
            if app == "virtualbox":
                continue
            key = (
                chord(raw)
                if app == "bash" and spec.get("native")
                else normalize(app, raw)
            )
            if (
                app == "neovim"
                and key
                in (
                    "q",
                    "d",
                    "y",
                    "u",
                    "i",
                    "a",
                    "v",
                    "x",
                    "h",
                    "j",
                    "k",
                    "l",
                    "w",
                    "b",
                    "g",
                    "Escape",
                    "Return",
                    "Space",
                )
                and not spec.get("native")
            ):
                yield name, "warning", f"{raw} shadows a common Vim key or prefix"
            if app in ("neovim", "bash", "zellij"):
                key = {
                    "Ctrl+i": "Tab",
                    "Ctrl+m": "Return",
                    "Ctrl+h": "BackSpace",
                    "Ctrl+Space": "Ctrl+@",
                }.get(key, key)
            if app in ("neovim", "zellij", "bash") and (
                "Ctrl+Shift+" in key or "Ctrl+Alt+" in key
            ):
                yield (
                    name,
                    "warning",
                    "Terminal protocols may collapse or intercept these modifiers",
                )
            if (
                app == "sway"
                and spec["mode"] == "default"
                and "+" not in key
                and not key.startswith("XF86")
                and key != "Print"
            ):
                yield name, "warning", "An unmodified global key prevents normal typing"
            if key.startswith("Ctrl+Alt+F"):
                yield (
                    name,
                    "warning",
                    "Linux or the VM host may intercept this console key",
                )
            for other, target in seen.setdefault(key, []):
                pair = {app, target["app"]}
                native = spec.get("native") or target.get("native")
                if len(pair) == 1:
                    if spec["mode"] != target["mode"] and not (
                        app == "neovim"
                        and set(spec["mode"]) & set(target["mode"])
                        and "review" not in (spec["mode"], target["mode"])
                    ):
                        continue
                    level = "warning" if native else "error"
                elif "sway" in pair:
                    if (target if target["app"] == "sway" else spec)[
                        "mode"
                    ] != "default":
                        continue
                    level = "warning"
                elif (
                    "firefox" in pair
                    or pair == {"bash", "neovim"}
                    or (
                        "zellij" in pair
                        and (target if target["app"] == "zellij" else spec)["mode"]
                        == "normal"
                        and "kitty" not in pair
                    )
                ):
                    continue
                else:
                    level = "warning"
                yield name, level, f"{key} also used by {other} ({target['mode']})"
            seen[key].append((name, spec))
