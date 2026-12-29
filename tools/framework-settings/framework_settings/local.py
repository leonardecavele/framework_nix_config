"""Small private, non-secret state files. Check for concurrent edits when saving."""

import json
import os
from pathlib import Path
from typing import Literal

from .model import Values, decode
from .resources import regular
from .storage import atomic, private


def active(path: Path = Path("/etc/framework/settings.json")) -> Values:
    # NixOS links this system-owned snapshot to the store. User state stays no-follow.
    return (
        decode(regular(path.resolve(strict=True), 131072))["values"]
        if path.is_file()
        else {}
    )


class Local:
    def __init__(self, name: str):
        self.path = (
            Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
            / "framework"
            / (name + ".json")
        )
        self.raw = (
            regular(self.path, 131072)
            if self.path.exists(follow_symlinks=False)
            else None
        )
        self.data = decode(self.raw) if self.raw else {}

    def save(self, data: Values | None = None) -> None:
        if data is None:
            data = self.data
        private(self.path.parent)
        raw = json.dumps(data, indent=2).encode()
        if len(raw) > 131072:
            raise ValueError("Too many saved folders")
        atomic(self.path, raw, self.raw)
        self.data = data
        self.raw = raw


class DesktopState(Local):
    """Keep the desktop usable if its optional history or pins cannot be read."""

    error = ""

    def __init__(self, name: Literal["projects", "taskbar"]):
        try:
            super().__init__(name)
            if self.raw == b"":
                raise ValueError("Empty file")
            self.validate(self.data)
        except (OSError, ValueError, RecursionError):
            self.data = {}
            self.error = (
                f"Cannot load {self.path}. Check the file before saving changes."
            )

    def validate(self, data: Values) -> None:
        keys, mapping = (
            (("pins",), "matches")
            if self.path.stem == "taskbar"
            else (("roots", "recent", "manual"), "exceptions")
        )
        for key in keys:
            items = data.get(key, [])
            if not isinstance(items, list) or not all(map(valid_text, items)):
                raise ValueError(f"Invalid {key}")
        pairs = data.get(mapping, {})
        if not isinstance(pairs, dict) or not all(
            valid_text(k) and valid_text(v) for k, v in pairs.items()
        ):
            raise ValueError(f"Invalid {mapping}")

    def save(self, data: Values | None = None) -> None:
        if self.error:
            raise ValueError(self.error)
        self.validate(self.data if data is None else data)
        super().save(data)


def valid_text(value: object) -> bool:
    # GTK needs UTF-8. Unicode spaces and combining marks are valid in paths.
    return (
        isinstance(value, str)
        and bool(value)
        and all(ord(c) >= 32 and not 0xD800 <= ord(c) <= 0xDFFF for c in value)
    )
