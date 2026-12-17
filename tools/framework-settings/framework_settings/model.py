"""The versioned contract shared by build-time validation, imports and the UI."""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from . import bindings, resources

Values = dict[str, Any]
Severity = Literal["error", "warning"]


def unique(pairs: list[tuple[str, Any]]) -> Values:
    result: Values = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Duplicate key: {name}")
        result[name] = value
    return result


def decode(raw: bytes) -> Values:
    obj = json.loads(raw, object_pairs_hook=unique)
    if type(obj) != dict:
        raise ValueError("Expected a JSON object")
    return obj


@dataclass(frozen=True)
class Issue:
    key: str
    level: str
    message: str

    def __str__(self) -> str:
        return f"{self.level.upper()}  {self.key} · {self.message}"


def normalized(values: Values) -> Values:
    return {
        k: v.upper()
        if k in {"appearance.accent", "appearance.surface", "appearance.text"}
        and isinstance(v, str)
        else v
        for k, v in values.items()
    }


def changes(old: Values, new: Values) -> Values:
    return {k: v for k, v in new.items() if old.get(k) != v}


def display(value: Any) -> str:
    if type(value) == list:
        return ", ".join(value) or "Unbound"
    if type(value) == bool:
        return "On" if value else "Off"
    return str(value)


class Schema:
    def __init__(self, directory: Path):
        schema = decode(resources.regular(directory / "schema.json"))
        if schema.get("version") != 1:
            raise ValueError("Unsupported schema. Update Framework Config first.")
        self.sections: list[str] = schema["sections"]
        self.fields: Values = schema["settings"]
        self.themes = decode(resources.regular(directory / "themes.json"))
        self.defaults = {k: v["default"] for k, v in self.fields.items()}
        self.local = directory / "local"

    def load(self, raw: bytes) -> Values:
        doc = decode(raw)
        version = doc.get("version")
        if (
            type(version) != int
            or version not in (0, 1)
            or set(doc) != {"version", "values"}
            or type(doc["values"]) != dict
        ):
            raise ValueError(
                "Expected version 1 and a values object. Newer files are never downgraded."
            )
        values = doc["values"]
        # Legacy single-key input is upgraded only on explicit save.
        if version == 0:
            values = {
                k: [v] if k.startswith("keybindings.") and type(v) == str else v
                for k, v in values.items()
            }
        unknown = set(values) - self.fields.keys()
        if unknown:
            raise ValueError(f"Unknown settings: {', '.join(sorted(unknown))}")
        result = self.defaults | normalized(values)
        for key in values:
            self.check(key, result[key])
        # An existing custom shortcut always wins over a newly introduced default.
        taken = {
            bindings.normalize("sway", chord)
            for key in values
            if key.startswith("keybindings.sway.")
            and self.fields[key]["mode"] == "default"
            for chord in result[key]
        }
        for key, spec in self.fields.items():
            if (
                spec.get("fallback")
                and key not in values
                and bindings.normalize("sway", spec["default"][0]) in taken
            ):
                result[key] = []
        return result

    def encode(self, values: Values) -> bytes:
        doc = {"version": 1, "values": changes(self.defaults, values)}
        return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()

    def check(self, key: str, value: Any) -> None:
        field = self.fields[key]
        kind = field["type"]
        ok = False
        if field.get("native") and value != field["default"]:
            raise ValueError(f"{key} is externally managed")
        if kind == "boolean":
            ok = type(value) == bool
        elif kind in ("integer", "number"):
            ok = (
                type(value) == int or kind == "number" and type(value) == float
            ) and field["min"] <= value <= field["max"]
        elif kind == "binding":
            ok = (
                type(value) == list
                and len(value) <= 6
                and (bool(value) or not field.get("required"))
            )
            if ok and not field.get("native"):
                for entry in value:
                    if type(entry) != str or len(entry) > 40:
                        raise ValueError(f"{key} needs short key names")
                    bindings.normalize(field["app"], entry)
        elif type(value) == str:
            if kind == "choice":
                ok = value in field["choices"]
            elif kind in ("theme", "wallpaper"):
                ok = bool(resources.LOCAL.fullmatch(value)) or (
                    value in self.themes if kind == "theme" else value == "mars-express"
                )
            elif kind == "text":
                ok = bool(value.strip() and re.fullmatch(field["pattern"], value))
        if not ok:
            raise ValueError(
                f"Invalid {kind} for {key}. Check the range, format or required binding."
            )

    def issues(
        self, values: Values, local: dict[str, Path] | None = None
    ) -> list[Issue]:
        issues = []
        for key, value in values.items():
            try:
                self.check(key, value)
                kind = self.fields[key]["type"]
                if kind in ("theme", "wallpaper") and value.startswith("local-"):
                    if local is None and self.local.is_symlink():
                        raise ValueError("Unsafe local directory")
                    resources.verify(
                        self.local / value if local is None else local[kind],
                        value,
                        kind,
                    )
                    issues.append(
                        Issue(
                            key,
                            "warning",
                            "Local asset. Back it up separately. It is not portable or committed.",
                        )
                    )
            except (ValueError, OSError) as exc:
                issues.append(Issue(key, "error", str(exc)))
        if any(i.level == "error" for i in issues):
            return issues
        if values.get("appearance.paper") == "custom":
            from .palette import ROLES, derive

            try:
                derive(*(values["appearance." + role] for role in ROLES))
            except ValueError as exc:
                issues.append(Issue("appearance.text", "error", str(exc)))
        issues.extend(Issue(*args) for args in bindings.conflicts(self.fields, values))
        if values["desktop.batteryWarning"] <= values["desktop.batteryCritical"]:
            issues.append(
                Issue(
                    "desktop.batteryWarning",
                    "error",
                    "Low battery must be above the critical threshold",
                )
            )
        if values["terminal.opacity"] < 0.6:
            issues.append(
                Issue("terminal.opacity", "warning", "Text may be hard to read")
            )
        if values["bootloader.resolution"] != "1920x1080" and values[
            "bootloader.theme"
        ] not in ("standard", "oldbios"):
            issues.append(
                Issue(
                    "bootloader.resolution",
                    "warning",
                    "Check UEFI modes and theme geometry before rebooting",
                )
            )
        if not values["development.lsp"]:
            issues.append(
                Issue(
                    "development.lsp",
                    "warning",
                    "Semantic edits and diagnostics need an attached server",
                )
            )
        return issues

    def validate(self, values: Values, local: dict[str, Path] | None = None) -> None:
        errors = [i for i in self.issues(values, local) if i.level == "error"]
        if errors:
            raise ValueError("\n".join(map(str, errors)))

    def select(
        self,
        values: Values,
        section: str = "",
        search: str = "",
        app: str = "",
        category: str = "",
        modified: bool = False,
        advanced: bool = False,
    ) -> list[str]:
        rows = []
        for key, spec in self.fields.items():
            if (not search and section and not key.startswith(section + ".")) or (
                modified and values[key] == self.defaults[key]
            ):
                continue
            if (app and spec.get("app") != app) or (
                category and spec.get("category") != category
            ):
                continue
            if (
                spec.get("advanced") and not advanced and not search and not modified
            ) or any(values[k] != v for k, v in spec.get("when", {}).items()):
                continue
            text = " ".join(
                [
                    key,
                    display(values[key]),
                    display(self.defaults[key]),
                    *(spec.get(k, "") for k in ("category", "mode", "help", "title")),
                ]
            )
            if spec["type"] == "theme":
                text += " " + " ".join(
                    f"{slug} {theme['name']} {theme['author']}"
                    for slug, theme in self.themes.items()
                )
            if all(word in text.lower() for word in search.lower().split()):
                rows.append(key)
        return rows
