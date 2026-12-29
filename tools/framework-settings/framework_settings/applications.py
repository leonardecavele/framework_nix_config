"""Desktop IDs are persistent; Sway identities, titles and PIDs are session data."""

import os
import select
import signal
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from . import workspace
from .local import DesktopState

DEFAULTS = ("firefox", "kitty", "feishin", "discord", "nvim", "webstorm")
ALIASES = {
    "framework-main": "kitty",
    "framework-floating": "kitty",
    "framework-tool": "kitty",
    "framework-neovim": "nvim",
    "neovim": "nvim",
    "org.mozilla.firefox": "firefox",
    "com.discordapp.discord": "discord",
}
GENERIC = {"java", "electron", "python", "python3", "sun-awt-x11-xframepeer"}


def normalized(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(c)
    )


def rank(query, title, detail=""):
    name = normalized(title)
    query = normalized(query.strip())
    if not query or query == name:
        return 0
    if name.startswith(query):
        return 1
    if query in name:
        return 2
    if all(word in name + " " + normalized(detail) for word in query.split()):
        return 3
    return None


class Catalog:
    def __init__(self, entries):
        self.apps = {}
        self.ids = {}
        for info in entries:
            key = info.get_id()
            if key and key.endswith(".desktop") and info.should_show():
                self.apps[key] = info
        for key, info in self.apps.items():
            short = key[:-8].casefold()
            self.ids[short] = key
            if short.startswith("jetbrains-"):
                self.ids.setdefault(short[10:], key)
            if wm := getattr(info, "get_startup_wm_class", lambda: None)():
                self.ids.setdefault(wm.casefold(), key)
        for key in ("webstorm", "goland", "rustrover", "clion", "pycharm"):
            if key in self.ids:
                self.ids.setdefault("jetbrains-" + key, self.ids[key])

    def identify(self, identity):
        name = identity.casefold().removesuffix(".desktop")
        if name not in GENERIC:
            return self.ids.get(ALIASES.get(name, name))

    def title(self, key: str) -> str:
        if key in self.apps:
            return {"nvim.desktop": "Neovim", "kitty.desktop": "Kitty"}.get(
                key, self.apps[key].get_display_name() or key
            ) or key
        return key.removeprefix("?").removesuffix(".desktop")

    def image(self, key):
        info = self.apps.get(key)
        icon = info and info.get_icon()
        return (icon and icon.to_string()) or "application-x-executable"


class Tasks:
    def __init__(self, catalog, state: DesktopState):
        self.catalog = catalog
        self.state = state
        self.groups = {}
        self.history = []
        self.windows = []
        self.sort()

    def recover(self):
        if not self.state.error:
            return False
        self.state = DesktopState("taskbar")
        if self.state.error:
            return False
        self.sort()
        return True

    @property
    def pins(self):
        default = [key for name in DEFAULTS if (key := self.catalog.identify(name))]
        return list(dict.fromkeys(self.state.data.get("pins", default)))

    def change(self, key, action, identity=None):
        pins = self.pins
        data = self.state.data.copy()
        if action == "unpin":
            pins.remove(key)
        elif action == "pin" and key in self.catalog.apps:
            if key not in pins:
                pins.append(key)
            if identity:
                if identity.casefold() in GENERIC:
                    raise ValueError(
                        "This identity is shared. Pin the app from All apps."
                    )
                data["matches"] = {**data.get("matches", {}), identity: key}
        elif action in ("left", "right"):
            i = pins.index(key)
            j = max(0, min(i + (-1 if action == "left" else 1), len(pins) - 1))
            pins.insert(j, pins.pop(i))
        else:
            raise ValueError("Choose an installed application.")
        self.state.save({**data, "pins": pins})
        self.sort()

    def sort(self):
        order = [*self.pins, *self.groups]
        groups = {}
        for win in self.windows:
            if win.identity == workspace.PANEL:
                continue
            key = self.catalog.identify(win.identity) or self.state.data.get(
                "matches", {}
            ).get(win.identity)
            groups.setdefault(key or "?" + win.identity, []).append(win)
        self.groups = {
            key: groups.get(key, [])
            for key in dict.fromkeys(order + list(groups))
            if key in groups or key in self.pins
        }

    def update(self, windows):
        self.windows = windows
        self.history = [i for i in self.history if any(w.id == i for w in windows)]
        for win in windows:
            if win.active:
                self.history = [win.id] + [i for i in self.history if i != win.id]
        self.sort()

    def recent(self, key):
        windows = self.groups[key]
        return next((w for i in self.history for w in windows if w.id == i), windows[0])

    def rows(self, badge=""):
        for key, windows in self.groups.items():
            status = (
                "active"
                if any(w.active for w in windows)
                else "open"
                if windows
                else "closed"
            )
            yield (
                key,
                self.catalog.title(key),
                self.catalog.image(key),
                status,
                (badge if key == "discord.desktop" else "")
                or ("•" if any(w.urgent for w in windows) else ""),
            )


def discord_badge(count=None, visible=False, attention=False):
    if visible is True and type(count) is int and count > 0:
        return str(count) if count < 10 else "9+"
    return "•" if attention is True else ""


class DiscordCounter:
    """Only keep the current sender's public launcher properties."""

    def __init__(self):
        self.owner = ""
        self.pid = 0
        self.props = {}
        self.badge = ""

    def update(self, owner, pid, props):
        if not owner or not pid:
            return
        if (self.owner, self.pid) != (owner, pid):
            self.props = {}
        self.owner, self.pid = owner, pid
        for key in ("count", "count-visible", "urgent"):
            if key in props:
                value = props[key]
                if type(value) is (int if key == "count" else bool):
                    self.props[key] = value
                else:
                    self.props.pop(key, None)
        self.badge = discord_badge(
            self.props.get("count"),
            self.props.get("count-visible", False),
            self.props.get("urgent", False),
        )

    def lost(self, owner):
        if not self.owner or self.owner != owner:
            return False
        self.owner = ""
        self.pid = 0
        self.props.clear()
        self.badge = ""
        return True


def process(pid):
    path = Path(f"/proc/{pid}")
    if (
        pid <= 1
        or pid in (os.getpid(), os.getppid())
        or path.stat().st_uid != os.getuid()
    ):
        raise ValueError("Not a separate process owned by this user.")
    exe = os.readlink(path / "exe")
    if Path(exe).name.casefold().strip(".").removesuffix("-wrapped") in GENERIC | {
        "sway",
        "swaylock",
        "waybar",
        "systemd",
        "bash",
        "zellij",
        "dbus-daemon",
        "kitty",
        "sh",
    }:
        raise ValueError("Shared or session process. Use Close window instead.")
    return (path / "stat").read_text().rsplit(")", 1)[1].split()[19], exe


@dataclass(frozen=True)
class Scope:
    targets: frozenset[tuple[int, int, str]]
    processes: dict[int, tuple[str, str]]

    @classmethod
    def inspect(cls, windows, all_windows):
        pids = {w.pid for w in windows}
        if (
            not windows
            or any(not w.native for w in windows)
            or any(w.pid in pids and w not in windows for w in all_windows)
        ):
            raise ValueError("Shared or unverified window process. Use Close window.")
        return cls(
            frozenset(w.target for w in windows), {pid: process(pid) for pid in pids}
        )

    def send(self, windows, force=False):
        # Open every pidfd before validating the complete selection again.
        handles = {}
        try:
            for pid in self.processes:
                handles[pid] = os.pidfd_open(pid)
            live = workspace.snapshot()
            ids = {win.id for win in windows}
            if Scope.inspect([w for w in live if w.id in ids], live) != self:
                raise ValueError("The selection changed. Open the menu again.")
            for handle in handles.values():
                signal.pidfd_send_signal(
                    handle, signal.SIGKILL if force else signal.SIGTERM
                )
            if not force:
                pending = list(handles.values())
                while pending:
                    ready = select.select(pending, [], [], 3.0)[0]
                    if not ready:
                        return False
                    pending = [fd for fd in pending if fd not in ready]
            return True
        finally:
            for handle in handles.values():
                os.close(handle)
