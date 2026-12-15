"""Small private, non-secret state files. Check for concurrent edits when saving."""

import json
import os
from pathlib import Path

from .model import Values, decode
from .resources import regular
from .storage import atomic, private


def active() -> Values:
    path = Path("/etc/framework/settings.json")
    return decode(regular(path))["values"] if path.is_file() else {}


class Local:
    def __init__(self, name: str):
        self.path = (
            Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
            / "framework"
            / (name + ".json")
        )
        self.raw = regular(self.path, 131072) if self.path.exists() else None
        self.data = decode(self.raw) if self.raw else {}

    def save(self) -> None:
        private(self.path.parent)
        raw = json.dumps(self.data, indent=2).encode()
        if len(raw) > 131072:
            raise ValueError("Too many saved folders")
        atomic(self.path, raw, self.raw)
        self.raw = raw
