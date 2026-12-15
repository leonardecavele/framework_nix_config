"""Resolve a handler through the same XDG database used by graphical applications."""

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .session import query, run

DESKTOP = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]*[.]desktop")


def handlers(mime: str) -> list[str]:
    return list(
        dict.fromkeys(
            word
            for word in query("gio", "mime", mime).split()
            if DESKTOP.fullmatch(word)
        )
    )


def choices(spec: dict[str, Any], draft: str) -> tuple[str, dict[str, str]]:
    mime = spec["mime"][0]
    available = handlers(mime)
    current = available[0] if available else "Unavailable"
    heading = f"{spec['title']}   /   {mime}\nEffective   {current}     Draft   {draft}"
    if current != draft:
        heading += "\nPersonal XDG rules take priority. Check ~/.config/mimeapps.list after applying."
    return heading, {spec["default"]: "Reset   /   " + spec["default"]} | {
        item: item for item in available if item != spec["default"]
    }


def resolve(raw: str, types: dict[str, str]) -> tuple[str, str]:
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", raw):
        url = urlsplit(raw)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username is not None
            or any(c.isspace() for c in raw)
        ):
            raise ValueError("Only HTTP and HTTPS links are supported")
        return "x-scheme-handler/" + url.scheme, raw
    path = Path(raw).resolve(strict=True)
    if path.is_dir():
        return "inode/directory", str(path)
    if (
        not path.is_file()
        or os.access(path, os.X_OK)
        or path.suffix.lower() == ".desktop"
    ):
        raise ValueError("Refusing executable, launcher or special file")
    mime = run("xdg-mime", "query", "filetype", str(path))
    if mime not in types:
        if not mime.startswith("text/"):
            raise ValueError("No safe rule for " + mime)
        mime = "text/plain"
    return mime, str(path)


def open_target(args: list[str]) -> None:
    if args[:1] == ["--"]:
        args = args[1:]
    if len(args) != 1 or not args[0]:
        raise ValueError("Usage: open [--] FILE|DIRECTORY|URL")
    if not (os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY")):
        raise ValueError("A graphical session is required")
    mime, target = resolve(
        args[0], json.loads(Path("/etc/framework/mime.json").read_text())
    )
    selected = handlers(mime)
    if not selected:
        raise ValueError("No installed handler for " + mime)
    roots = [
        os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")),
        *os.environ.get("XDG_DATA_DIRS", "/run/current-system/sw/share").split(":"),
    ]
    for root in roots:
        entry = Path(root) / "applications" / selected[0]
        if entry.is_absolute() and entry.is_file():
            # The viewer inherits GIO's streams. A pipe would wait until the window closes.
            run("gio", "launch", str(entry), target, capture=False)
            return
    raise ValueError("Missing desktop entry for " + selected[0])
