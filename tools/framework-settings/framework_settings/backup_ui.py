"""User decisions around the private SMB profile, recovery and restoration."""

import asyncio
import json
import secrets
from pathlib import Path
from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import HorizontalScroll, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static

from . import backup as b
from .dialogs import Controls, Picker
from .local import Local


class Credentials(ModalScreen[dict[str, str]]):
    BINDINGS: ClassVar[list[BindingType]] = [("escape", "dismiss", "Cancel")]

    def __init__(self, title: str, fields: dict[str, tuple[str, str]]):
        super().__init__()
        self.heading = title
        self.fields = fields

    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="dialog"):
            yield Static(self.heading, classes="heading", markup=False)
            for name, (label, value) in self.fields.items():
                yield Static(label, markup=False)
                yield Input(value, id=name, password=name == "password", compact=True)
            with HorizontalScroll(classes="buttons", can_focus=False):
                yield Button("Cancel", id="cancel", compact=True)
                yield Button("Continue", id="continue", compact=True, variant="primary")

    def on_input_submitted(self) -> None:
        self.focus_next()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        else:
            self.dismiss(
                {name: self.query_one("#" + name, Input).value for name in self.fields}
            )


async def configure(panel: Controls, state: Local) -> None:
    data = state.data
    fields = {
        "host": ("Private LAN IPv4", data.get("host", "")),
        "user": ("SMB user", data.get("user", "")),
        "domain": ("Domain (optional)", data.get("domain", "")),
        "password": ("SMB password", ""),
        "share": ("Share (leave blank to list)", data.get("share", "")),
        "folder": (
            "Dedicated subfolder",
            data.get("folder", "framework/" + Path.home().name),
        ),
    }
    result = await panel.app.push_screen_wait(
        Credentials(
            "Connect NAS   /   Use an existing SMB share with a dedicated account allowed to read and write its folder.",
            fields,
        )
    )
    if not result:
        return
    password = result.pop("password")
    if not password:
        raise ValueError("Enter the SMB password")
    b.validate(result | {"share": result["share"] or "list"})
    network = await asyncio.to_thread(b.network, result["host"])
    if not await panel.review(
        "Trust this local network?",
        f"NetworkManager profile   {network}\nNAS   {result['host']}\nOnly approve on your private LAN. Credentials will be sent to this server.",
        "Trust & test",
    ):
        return
    profile = data | result | {"network": network}
    repo = await asyncio.to_thread(b.Repository, profile, password)
    if not result["share"]:
        if await asyncio.to_thread(b.network, profile["host"]) != network:
            raise RuntimeError(b.TRUST)
        shares = json.loads(
            await asyncio.to_thread(repo.remote, "lsjson", "nas:", "--dirs-only")
        )
        choice = await panel.choose(
            "SMB share", {str(i): row["Name"] for i, row in enumerate(shares)}
        )
        if choice is None:
            return
        profile["share"] = shares[int(choice)]["Name"]
        b.validate(profile)
        repo = await asyncio.to_thread(b.Repository, profile, password)
    if not await panel.review(
        "Save local SMB profile?",
        b.destination(profile)
        + "\nTest access with a temporary file. No repository will be created.",
        "Test & save",
    ):
        return

    def save() -> None:
        with b.locked():
            if Local("backup").raw != state.raw:
                raise ValueError("Backup profile changed. Reopen Connect NAS.")
            if b.network(profile["host"]) != network:
                raise RuntimeError(b.TRUST)
            if profile.get("id"):
                repo.identity(b.secret("Restic"))
            repo.test()
            b.secret("SMB", password)
            state.data = profile
            state.save()

    await asyncio.to_thread(save)
    await panel.review(
        "Access verified",
        "Password stored in the Login keyring. Choose Create encrypted backup or Connect existing backup if this computer is new.",
    )


async def connect(panel: Controls, state: Local, create: bool) -> None:
    data = state.data
    if not data.get("host"):
        raise ValueError("Connect NAS first")
    if data.get("id"):
        raise ValueError("Already linked. Use Test connection or Back up now.")
    key = ""
    if create:
        if not await panel.review(
            "Initialize empty folder?",
            b.destination(data)
            + "\nThe next screen will show a private recovery key once. Stop screen sharing, logging and recording first.",
            "Generate recovery key",
        ):
            return
        key = secrets.token_urlsafe(32)
        if not await panel.review(
            "Save this key away from this computer",
            key
            + "\n\nKeep this in a separate password manager or on paper. Do not copy it to a session clipboard. You will need it after reinstalling.",
            "I saved it offline",
        ):
            return
    result = await panel.app.push_screen_wait(
        Credentials(
            "Verify recovery key" if create else "Connect existing backup",
            {"password": ("Restic recovery key", "")},
        )
    )
    if not result:
        return
    supplied = result["password"]
    if not supplied or (
        create and not secrets.compare_digest(key.encode(), supplied.encode())
    ):
        raise ValueError("Recovery key not confirmed")
    status = await asyncio.to_thread(
        b.operate, "init" if create else "connect", supplied
    )
    if await panel.review(status, b.description(Local("backup").data), "Back up now"):
        await panel.review("Backups", await asyncio.to_thread(b.operate, "copy"))


async def handle(panel: Controls, task: str) -> None:
    state = Local("backup")
    data = state.data
    (Path.home() / "Backup").mkdir(mode=0o700, exist_ok=True)
    if task == "smb":
        await configure(panel, state)
    elif task == "coverage":
        await panel.review("Coverage & schedule", b.description(data))
    elif task == "forget":
        if await panel.review(
            "Forget local access?",
            "Confirm you have the recovery key elsewhere. Remove this computer’s SMB and Restic credentials and profile only. Remote accounts and snapshots stay intact.",
            "Forget",
        ):

            def forget() -> None:
                with b.locked():
                    if Local("backup").raw != state.raw:
                        raise ValueError("Backup profile changed. Review access again.")
                    b.secret("SMB", "")
                    b.secret("Restic", "")
                    state.data = {}
                    state.save()

            await asyncio.to_thread(forget)
    elif task in ("add", "remove"):
        paths = data.setdefault("extra", [])
        if task == "add":
            path = await panel.app.push_screen_wait(
                Picker("Add local folder", directory=True)
            )
            if not path:
                return
            path = path.resolve(strict=True)
            if (
                path == Path.home()
                or not path.is_relative_to(Path.home())
                or any(
                    path == other or path in other.parents or other in path.parents
                    for other in b.folders(data)
                )
            ):
                raise ValueError("Choose a separate subfolder of your home directory")
            if not await panel.review(
                "Include this folder?",
                str(path)
                + "\nAll files, including hidden files on the same filesystem, will be backed up.",
                "Include",
            ):
                return
            paths.append(str(path))
        else:
            choice = await panel.choose(
                "Stop covering folder", {str(i): p for i, p in enumerate(paths)}
            )
            if choice is None:
                return
            paths.pop(int(choice))
        with b.locked():
            state.save()
    elif task in ("connect", "create"):
        await connect(panel, state, task == "create")
    elif task == "snapshots":
        snapshots = json.loads(await asyncio.to_thread(b.operate, "snapshots"))
        items = {
            s["id"]: s["time"][:19]
            + "   "
            + s["short_id"]
            + "   "
            + ", ".join(s["paths"])
            for s in reversed(snapshots)
        }
        selected = await panel.choose("Restore into a new folder", items)
        if selected and await panel.review(
            "Restore snapshot?",
            items[selected]
            + "\nA new ~/Restored-… folder will be created. Originals stay intact.",
            "Restore",
        ):
            await panel.review(
                "Restore", await asyncio.to_thread(b.operate, "restore", selected)
            )
    elif task == "retention":
        groups = json.loads(await asyncio.to_thread(b.operate, "preview"))
        remove = [s for g in groups for s in (g.get("remove") or [])]
        if not remove:
            await panel.review(
                "Keep 12 latest and 12 monthly per group", "No snapshots to remove."
            )
        elif await panel.review(
            "Forget only the listed snapshots?",
            "Keep 12 latest and 12 monthly per group. No automatic pruning.\n"
            + "\n".join(s["id"] + "  " + s["time"] for s in remove),
            "Forget listed",
        ):
            await panel.review(
                "Retention",
                await asyncio.to_thread(
                    b.operate, "forget", " ".join(s["id"] for s in remove)
                ),
            )
    else:
        await panel.review("Backups", await asyncio.to_thread(b.operate, task))
