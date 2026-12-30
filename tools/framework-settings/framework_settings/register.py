"""Columns and labels for the Settings register. No widget or filesystem state."""

from rich.text import Text

from .model import Issue, Values, changes, display
from .storage import Session

# First settings in the overview also provide the live category summary.
CATEGORIES = {
    "bootloader": (
        "Boot menu",
        "GRUB theme, timeout and default entry",
        "bootloader.theme",
    ),
    "keybindings": ("Shortcuts", "Edit keys and check for conflicts", ""),
    "appearance": (
        "Appearance",
        "Wallpaper, typography and lock screen",
        "appearance.wallpaper",
    ),
    "terminal": ("Terminal", "Kitty, Zellij and Bash", "terminal.size"),
    "desktop": ("Windows", "Windows, notifications and idle lock", "desktop.lock"),
    "neovim": ("Neovim", "Navigation, formatting and panels", "neovim.indent"),
    "general": (
        "General",
        "Name, language, keyboard and time zone",
        "general.hostname",
    ),
    "applications": (
        "Applications",
        "Music, browser and system monitor",
        "applications.feishin",
    ),
    "editors": (
        "Editors",
        "Project defaults, JetBrains and IdeaVim",
        "editors.default",
    ),
    "development": (
        "Development",
        "Toolchains, language servers and Docker",
        "development.lsp",
    ),
    "system": ("Maintenance", "Maintenance, logs and recovery", "system.gc"),
}


def name(section: str) -> str:
    return CATEGORIES.get(section, (section.title(), "", ""))[0]


def status(s: Session) -> str:
    parts = []
    if s.readonly:
        parts.append("Read only")
    if s.unverified:
        parts.append("Apply failed" if s.last_phase == "failed" else "Apply unverified")
    dirty = len(changes(s.saved, s.values))
    if dirty:
        parts.append(f"{dirty} unsaved")
    if not s.active or not s.profile_available:
        parts.append("System unknown")
    elif s.profile_target and not s.scheduled:
        parts.append("Next boot unknown")
    else:
        if s.profile_target:
            parts.append("Next boot pending")
        count = len(changes(s.scheduled or s.active, s.saved))
        if count:
            parts.append(f"{count} saved, not applied")
    return "  ·  ".join(parts) or "All changes applied"


def columns(width: int, fields: tuple[str, str, str, str]) -> Text:
    """Truncate by terminal cell width, including wide characters."""
    value = min(25, width // 6)
    label = min(39, width // 3)
    widths = [label, width - label - 2 * value, value, value]
    if width < 82:
        widths = [width // 2, 0, width // 4, width // 4]
    line = Text(no_wrap=True, overflow="ellipsis")
    for field, size in zip(fields, widths, strict=True):
        if size:
            part = Text(" ".join(field.splitlines()), overflow="ellipsis")
            part.truncate(max(1, size - 2), overflow="ellipsis", pad=True)
            line.append_text(part).append("  ")
    return line


def overview(s: Session, section: str) -> tuple[str, str, str, str]:
    title, description, key = CATEGORIES.get(section, (name(section), "", ""))
    keys = [k for k in s.values if k.startswith(section + ".")]
    dirty = sum(s.saved[k] != s.values[k] for k in keys)
    current = "Unknown"
    if section == "keybindings":
        current = f"{len(keys)} bindings"
    elif key and s.active:
        current = value(s, s.active, key)
        if section == "terminal":
            current = "Kitty " + current
        elif section == "desktop":
            current = "Lock " + current + " min"
        elif section == "neovim":
            current = "Indent " + current
        elif section in ("applications", "development", "system"):
            current = (
                {"applications": "Feishin", "development": "LSP", "system": "GC"}[
                    section
                ]
                + " "
                + current
            )
    return title, description, current, f"{dirty} edited" if dirty else "—"


def value(s: Session, values: Values | None, key: str) -> str:
    if values is None:
        return "Unknown"
    raw = display(values[key])
    if key == "bootloader.theme":
        return s.schema.themes.get(raw, {}).get("name", raw).removesuffix(" GRUB Theme")
    if key in ("appearance.wallpaper", "appearance.paper") and raw == "mars-express":
        return "Mars Express"
    if key in ("terminal.opacity", "terminal.floatOpacity"):
        return f"{values[key] * 100:g}%"
    if key in ("appearance.size", "terminal.size"):
        return f"{raw} pt"
    return raw


def row(
    s: Session, key: str, issues: list[Issue], shortcuts: bool
) -> tuple[str, str, str, str]:
    spec = s.schema.fields[key]
    title = spec["title"]
    if spec.get("app"):
        title = spec["app"] + " / " + title
    current = value(s, s.active, key)
    draft = value(s, s.values, key)
    description = spec.get("help", "")
    if shortcuts:
        description = ", ".join(s.values[key][1:]) or "—"
        if s.active:
            current = next(iter(s.active[key]), "Unbound")
    if any(i.key == key for i in issues):
        title = "! " + title
    if s.values[key] == s.saved[key]:
        if (s.scheduled or s.active or s.saved)[key] != s.saved[key]:
            draft = "Saved " + draft
        elif s.scheduled and s.active and s.active[key] != s.scheduled[key]:
            draft = "Boot " + draft
        else:
            draft = "—"
    return title, description, current, draft
