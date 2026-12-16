"""Everyday controls use the live session, independent of the configuration clone."""

import asyncio
import os
import shutil
import subprocess
from datetime import datetime
from typing import ClassVar

from rich.text import Text
from textual import work
from textual.app import App, ComposeResult
from textual.binding import BindingType
from textual.containers import HorizontalScroll
from textual.widgets import Button, OptionList, Static
from textual.widgets.option_list import Option

from . import session
from .dialogs import Controls, List

QUICK = {
    "power": "Battery",
    "profile": "Power profile",
    "network": "Wi-Fi & Ethernet",
    "bluetooth": "Bluetooth",
    "audio": "Audio output & apps",
    "microphone": "Microphone",
    "brightness": "Brightness",
}
PAGES = {
    "home": {
        "quick": "Quick controls",
        "accounts": "Accounts & Connections",
        "usb": "Removable USB drives",
        "backups": "Backups",
        "hardware": "Hardware & power",
        "maintenance": "Maintenance",
        "projects": "Projects",
        "media": "Clipboard & capture",
        "config": "Framework Config",
    },
    "media": {
        "pick": "Restore clipboard item",
        "delete": "Delete clipboard item",
        "wipe": "Clear session clipboard history",
        "annotate": "Select & annotate",
        "record": "Screen recording   /   status, start or stop",
        "config": "Default apps",
    },
    "quick": {
        **QUICK,
        "usb": "Removable USB drives",
        "accounts": "Accounts & Connections",
        "config": "Desktop preferences",
    },
    "hardware": {
        "power": "Battery & charge limit",
        "profile": "Power profile",
        "sleep": "Sleep & hibernation",
        "display": "Display profiles",
        "input": "Input, microphone & camera",
        "firmware": "Firmware status",
        "config": "Battery alerts & desktop",
    },
    "maintenance": {
        "report": "System, services & free space",
        "generations": "Protected generations & cleanup preview",
        "caches": "Measure caches",
        "updates": "Check stable updates",
        "config": "Maintenance policies, build & rollback",
    },
    "backups": {
        "coverage": "Status & covered folders",
        "smb": "Connect NAS",
        "create": "Create encrypted backup",
        "connect": "Connect existing backup",
        "test": "Test connection",
        "copy": "Back up now",
        "snapshots": "Browse snapshots & restore",
        "check": "Check integrity",
        "add": "Add folder",
        "remove": "Remove folder",
        "space": "Space used",
        "retention": "Preview retention",
        "forget": "Forget local credentials",
    },
    "accounts": {
        "smb": "SMB   /   Connect or edit",
        "test": "SMB   /   Test connection",
        "forget": "SMB   /   Forget local credentials",
        "backups": "Backups",
        "passwd": "Linux   /   Change password",
        "network": "Wi-Fi   /   NetworkManager",
        "bluetooth": "Bluetooth   /   BlueZ",
        "feishin": "Navidrome   /   Feishin",
    },
}
TITLES = {
    "hardware": "Hardware & power",
    "maintenance": "Maintenance",
    "backups": "Backups",
    "media": "Clipboard & capture",
    "home": "Framework Settings",
    "quick": "Quick controls",
    "accounts": "Accounts & Connections",
}
LINKS = {
    "hardware": "desktop",
    "maintenance": "system",
    "backups": "system",
    "media": "applications",
    "home": "overview",
    "quick": "desktop",
    "accounts": "applications",
}


def page_for(section: str) -> str:
    return next((key for key, v in LINKS.items() if v == section), "home")


class Daily(App[None]):
    CSS_PATH = "settings.tcss"
    ENABLE_COMMAND_PALETTE = False

    def __init__(self, page: str = "home", readonly: bool = False):
        super().__init__()
        self.theme = "textual-light"
        self.animation_level = "none"
        from .project_ui import Projects

        self.panel = (
            Projects(readonly)
            if page == "projects"
            else Panel(page, readonly, bool(os.environ.get("NVIM")))
        )

    def get_css_variables(self) -> dict[str, str]:
        from .palette import textual_colors

        return super().get_css_variables() | textual_colors()

    def on_mount(self) -> None:
        self.push_screen(self.panel, lambda _: self.exit())


class Panel(Controls):
    BINDINGS: ClassVar[list[BindingType]] = [
        ("escape,h,left,q", "back", "Back"),
        ("f1", "config", "Config"),
        ("r", "reload", "Refresh"),
    ]

    def __init__(
        self,
        page: str,
        readonly: bool = False,
        embedded: bool = False,
        linked: bool = False,
    ):
        super().__init__()
        self.history = [(page, 0)]
        self.readonly = readonly
        self.embedded = embedded
        self.linked = linked
        self.running = False

    @property
    def page(self) -> str:
        return self.history[-1][0]

    def compose(self) -> ComposeResult:
        yield Static(id="today", markup=False)
        yield Static(id="summary", classes="legend", markup=False)
        yield List(id="controls", markup=False)
        with HorizontalScroll(classes="buttons", can_focus=False):
            for key, label in (
                ("back", "Esc Back"),
                ("reload", "R Refresh"),
                ("config", "F1 Config"),
            ):
                yield Button(label, id=key, compact=True)

    def on_mount(self) -> None:
        self.set_interval(30, self.clock)
        self.show_page()

    def clock(self) -> None:
        self.query_one("#today", Static).update(
            f"{TITLES[self.page]}     /     {datetime.now():%a %d %b    %H:%M}"
            + ("    Read only" if self.readonly else "")
        )

    def show_page(self) -> None:
        self.clock()
        self.query_one("#summary", Static).update(
            "Session    /    Enter to open     ·     j k to move"
        )
        rows = self.query_one(List)
        rows.clear_options()
        for key, label in PAGES[self.page].items():
            if key == "feishin" and not shutil.which("feishin"):
                continue
            rows.add_option(Option(Text(label), id=key))
        rows.highlighted = min(self.history[-1][1], max(rows.option_count - 1, 0))
        rows.focus()
        self.status()

    @work(exclusive=True, group="status")
    async def status(self) -> None:
        if self.page == "maintenance":
            from .local import active

            keep = active().get("system.keep")
            self.query_one("#summary", Static).update(
                f"Keep at least {keep} system generations"
                if keep
                else "Running policy unavailable"
            )
        if self.page in ("accounts", "backups"):
            from .backup import stamp
            from .local import Local

            try:
                profile = Local("backup").data
                text = (
                    "No SMB profile"
                    if not profile
                    else "SMB profile saved   /   Last backup   "
                    + stamp(profile.get("success", 0))
                )
            except (OSError, ValueError):
                text = "Local profile unavailable"
            self.query_one("#summary", Static).update(text)
        if self.page == "quick":
            info = await asyncio.to_thread(session.snapshot)
            if self.page == "quick":
                for key, value in info.items():
                    self.query_one(List).replace_option_prompt(
                        key,
                        Text(
                            f"{QUICK[key]:<24}{value}",
                            overflow="ellipsis",
                            no_wrap=True,
                        ),
                    )

    def action_reload(self) -> None:
        if not self.running:
            self.status()
            self.clock()

    def action_back(self) -> None:
        if self.running:
            return
        if len(self.history) > 1:
            self.history.pop()
            self.show_page()
        else:
            self.dismiss()

    def action_config(self) -> None:
        self.select("config")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "back":
            self.action_back()
        elif event.button.id == "reload":
            self.action_reload()
        elif event.button.id:
            self.select(event.button.id)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option_id:
            self.select(event.option_id)

    @work
    async def select(self, key: str) -> None:
        if self.running or not self.is_current:
            return
        if key in PAGES:
            self.history[-1] = (self.page, self.query_one(List).highlighted or 0)
            self.history.append((key, 0))
            self.show_page()
            return
        if key == "config" and self.linked:
            self.dismiss(LINKS[self.page])
            return
        self.running = True
        self.query_one("#summary", Static).update(
            "Working    /    " + PAGES[self.page].get(key, key)
        )
        try:
            if key == "config":
                flags = (["--read-only"] if self.readonly else []) + (
                    ["--embedded"] if self.embedded else []
                )
                self.native("framework-config", "--section", LINKS[self.page], *flags)
            elif self.readonly:
                await self.review("Read only", "Session actions disabled.")
            else:
                await self.perform(key)
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
            await self.review("Action unavailable", str(exc))
        finally:
            self.running = False
            if self.is_current:
                self.query_one("#summary", Static).update(
                    "Session    /    Enter to open     ·     j k to move"
                )
                self.query_one(List).focus()
                self.status()

    async def perform(self, key: str) -> None:
        if key == "display":
            from .displays import configure

            await configure(self)
        elif key in ("power", "sleep", "input", "firmware"):
            from .hardware import handle

            await handle(self, key, self.embedded)
        elif self.page == "maintenance":
            from .maintenance import details

            result = await asyncio.to_thread(details, key)
            await self.review(PAGES["maintenance"][key], result)
        elif self.page == "backups" or key in ("smb", "test", "forget"):
            from .backup_ui import handle

            await handle(self, key)
        elif key == "projects":
            from .project_ui import Projects

            await self.app.push_screen_wait(Projects())
        elif self.page == "media":
            if key == "record":
                active = await asyncio.to_thread(
                    session.query,
                    "systemctl",
                    "--user",
                    "is-active",
                    "framework-record.service",
                )
                operation = "stop" if active == "active" else "start"
                if await self.review(
                    "Recording   /   "
                    + ("Active" if active == "active" else "Stopped"),
                    "Focused display, no audio. A notification shows the filename in ~/Videos/Recordings.",
                    operation.title(),
                ):
                    await asyncio.to_thread(
                        session.run,
                        "systemctl",
                        "--user",
                        operation,
                        "framework-record.service",
                        timeout=30,
                    )
            elif key == "annotate":
                session.detached("framework-annotate")
            elif key != "wipe" or await self.review(
                "Clear history",
                "Remove all items from this session’s history?",
                "Clear",
            ):
                await asyncio.to_thread(
                    session.run, "framework-clipboard", key, timeout=180
                )
        elif key in ("audio", "microphone"):
            self.native(
                "wiremix",
                "--tab",
                "input" if key == "microphone" else "output",
                "--mouse",
            )
        elif key in ("network", "bluetooth"):
            self.native(
                {
                    "network": "nmtui",
                    "bluetooth": "bluetuith",
                }[key]
            )
        elif key == "profile":
            output = await asyncio.to_thread(session.run, "powerprofilesctl", "list")
            choice = await self.choose(
                "Power profile",
                {
                    k: k.title()
                    for k in ("power-saver", "balanced", "performance")
                    if k + ":" in output
                },
            )
            if choice:
                await asyncio.to_thread(session.run, "powerprofilesctl", "set", choice)
        elif key == "brightness":
            choice = await self.choose(
                "Backlight",
                {
                    f"{n}%": f"{n}%"
                    for n in (5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100)
                },
            )
            if choice:
                await asyncio.to_thread(
                    session.run,
                    "brightnessctl",
                    "-c",
                    "backlight",
                    "-n",
                    "1",
                    "set",
                    choice,
                )
        elif key == "passwd":
            if await self.review(
                "Change Linux password",
                "Use the native prompt. If the Login keyring stays locked after signing in again, unlock it with your previous password and change its password too.",
                "Continue",
            ):
                self.native("passwd")
        elif key == "feishin":
            if await self.review(
                "Navidrome",
                "Connection status is managed in Feishin. Use Add server → Navidrome or edit/remove your server there. Removing a local login leaves your remote account intact.",
                "Open Feishin",
            ):
                session.detached("feishin", "--ozone-platform=wayland")
        elif key == "usb":
            devices = await asyncio.to_thread(session.removable)
            choice = await self.choose("Removable USB drives", devices)
            if choice and await self.review("USB drive", devices[choice], "Confirm"):
                if choice not in await asyncio.to_thread(session.removable):
                    raise ValueError("Drive list changed")
                op, path = choice.split()
                result = await asyncio.to_thread(
                    session.run, "udisksctl", op, "-b", path, timeout=45
                )
                await self.review("USB drive", result or "Done")
