"""Nix build step. Expand explicit tokens in native templates, never edit source."""

import json
import re
import sys
from pathlib import Path

from . import bindings, palette, resources
from .model import Schema, Values


def expand(text: str, schema: Schema | None, values: Values) -> str:
    lines = []
    for line in text.splitlines():
        if line.lstrip().startswith("@if:"):
            indent, condition, content = line.split("@", 2)
            line = indent + content.lstrip() if indent else content
            if not values[condition[3:]]:
                continue
        token = re.search(r"@(keybindings\.[A-Za-z0-9.]+)@", line)
        if token:
            assert schema is not None
            name = token[1]
            spec = schema.fields[name]
            if any(values[k] != v for k, v in spec.get("when", {}).items()):
                continue
            keys = [bindings.render(spec["app"], k) for k in values[name]]
            if keys and spec["app"] == "zellij":
                keys = [" ".join(keys)]
            lines.extend(line.replace(token[0], k) for k in keys)
        else:
            lines.append(line)
    output = "\n".join(lines) + "\n"
    for key, value in values.items():
        if not isinstance(value, list):
            output = output.replace(
                "@" + key + "@", json.dumps(value) if type(value) != str else value
            )
    return output


def terminal_keys(schema: Schema, prefs: Values, app: str) -> str:
    clear, add = [], []
    for name, spec in schema.fields.items():
        if spec.get("app") != app or "command" not in spec:
            continue
        for key in spec["default"]:
            code = bindings.render(app, key)
            clear.append(
                f"map {code} no_op"
                if app == "kitty"
                else f"""bind -m emacs-standard -r '{code}'"""
            )
        for key in prefs[name]:
            code = bindings.render(app, key)
            command = spec["command"]
            if name == "keybindings.bash.history" and prefs["terminal.atuin"]:
                add.append(f"""if declare -F atuin-bind >/dev/null; then
  atuin-bind -m emacs '{code}' atuin-search-emacs
else
  bind -m emacs-standard -x '"{code}": {command}'
fi""")
                continue
            if app == "kitty":
                add.append(f"map {code} {command}")
            else:
                flag = "-x " if spec.get("shell") else ""
                add.append(f"""bind -m emacs-standard {flag}'"{code}": {command}'""")
    return "\n".join(clear + add) + "\n"


def bar(text: str, prefs: Values) -> str:
    config = json.loads(text)
    shortcuts = {
        "terminal": (
            "Kitty",
            "kitty|framework-main|framework-floating",
            "swaymsg -q '[app_id=\"^framework-main$\"] focus' || kitty",
        ),
        "browser": (
            "Firefox",
            "firefox",
            "swaymsg -q '[app_id=\"^firefox$\"] focus' || firefox",
        ),
        "projects": ("Projects", "framework-projects", "framework-window projects"),
        "settings": ("Settings", "framework-settings", "framework-settings"),
        "config": ("Config", "framework-config", "framework-config"),
    }
    if prefs["applications.feishin"]:
        shortcuts["music"] = (
            "Feishin",
            "[Ff]eishin",
            "swaymsg -q '[app_id=\"(?i)^feishin$\"] focus' || feishin --ozone-platform=wayland",
        )
    # Use the focused app id on each output. Never pass window titles to a shell.
    for name, (label, pattern, command) in shortcuts.items():
        config["sway/window#" + name] = {
            "format": "{app_id}",
            "all-outputs": True,
            "rewrite": {f"^({pattern})$": "━━", f"^(?!({pattern})$).*": " "},
            "tooltip-format": label,
            "on-click": command,
        }
    return json.dumps(config, indent=2) + "\n"


def generate(
    directory: Path, templates: Path, out: Path, local: dict[str, Path]
) -> None:
    schema = Schema(directory)
    prefs = schema.load(resources.regular(directory / "preferences.json", 131072))
    schema.validate(prefs, local)
    out.mkdir()
    (out / "settings.json").write_text(
        json.dumps({"version": 1, "values": prefs}, sort_keys=True)
    )
    from .ideavim import config

    (out / "ideavimrc").write_text(config(prefs))
    # Native Vim commands do not appear in the runtime keymap list.
    native: dict[str, dict[str, str]] = {}
    for name, spec in schema.fields.items():
        if spec.get("app") == "neovim" and spec.get("native"):
            for key in prefs[name]:
                native.setdefault(spec["mode"], {})[key] = spec["title"]
    (out / "native.json").write_text(json.dumps(native))
    for kind, path in local.items():
        if path == Path("-"):
            continue
        for name, data in resources.contents(path).items():
            if (path / name).is_dir():
                continue
            dest = out / "wallpaper" if kind == "wallpaper" else out / "theme" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
    image = (
        "mars-express.jpg"
        if prefs["appearance.wallpaper"] == "mars-express"
        else "custom"
    )
    colors = palette.colors(directory, prefs["appearance.paper"], prefs)
    (out / "palette.json").write_text(json.dumps(colors, sort_keys=True))
    values = (
        prefs
        | palette.tokens(colors, prefs)
        | {
            "lock": "color=25282a"
            if prefs["appearance.lock"] == "solid"
            else "image=/etc/wallpapers/" + image,
            "ligatures": "never" if prefs["terminal.ligatures"] else "always",
            "tilingDrag": "enable" if prefs["desktop.drag"] else "disable",
            "historyFile": 2 * prefs["terminal.history"],
        }
    )
    for path in templates.rglob("*"):
        if not path.is_file():
            continue
        dest = out / path.relative_to(templates)
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = expand(path.read_text(), schema, values)
        if path.name in ("kitty.conf", "interactive.bash"):
            text += terminal_keys(schema, prefs, path.parent.name)
        if path.name == "config.json":
            text = bar(text, prefs)
        dest.write_text(text)


if __name__ == "__main__":
    generate(
        Path("settings"),
        Path("templates"),
        Path(sys.argv[1]),
        {"wallpaper": Path(sys.argv[2]), "theme": Path(sys.argv[3])},
    )
