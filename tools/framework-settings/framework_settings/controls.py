"""Shared session actions. Frontends own prompts, never the device policy."""

import asyncio
from typing import Protocol

from . import session
from .prompts import Prompts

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
        "update_manager": "System updates",
        "report": "System, services & free space",
        "generations": "Protected generations & cleanup preview",
        "caches": "Measure caches",
        "updates": "Compare releases only",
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
    if section == "updates":
        return "maintenance"
    return next((key for key, v in LINKS.items() if v == section), "home")


class SessionActions(Prompts, Protocol):
    @property
    def page(self) -> str: ...

    embedded: bool

    def native(self, *args: str) -> None: ...


async def perform(self: SessionActions, key: str) -> None:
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
        from .backup_actions import handle

        await handle(self, key)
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
                "Recording   /   " + ("Active" if active == "active" else "Stopped"),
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
            {f"{n}%": f"{n}%" for n in (5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100)},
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
            current = await asyncio.to_thread(session.removable)
            if current.get(choice) != devices[choice]:
                raise ValueError(
                    "Drive list changed. Reopen the drive list and try again."
                )
            _, op, path = choice.split()
            result = await asyncio.to_thread(
                session.run, "udisksctl", op, "-b", path, timeout=45
            )
            await self.review("USB drive", result or "Done")
