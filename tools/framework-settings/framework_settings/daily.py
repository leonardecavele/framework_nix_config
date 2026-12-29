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
from .controls import LINKS, PAGES, QUICK, TITLES, perform
from .dialogs import Controls, List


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

            try:
                policy = active()
                schedule = "Weekly on AC" if policy["system.autoPrepare"] else "Manual"
                retention = (
                    f"Keep {policy['system.keep']}+"
                    if policy["system.retention"]
                    else "Off"
                )
                summary = f"Prepare   {schedule}    ·    Cleanup   {retention}"
            except (KeyError, TypeError, OSError, ValueError):
                summary = "Running policy unavailable"
            self.query_one("#summary", Static).update(summary)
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
        target = "updates" if key == "update_manager" else LINKS[self.page]
        if key in ("config", "update_manager") and self.linked:
            self.dismiss(target)
            return
        self.running = True
        self.query_one("#summary", Static).update(
            "Working    /    " + PAGES[self.page].get(key, key)
        )
        try:
            if key in ("config", "update_manager"):
                flags = (["--read-only"] if self.readonly else []) + (
                    ["--embedded"] if self.embedded else []
                )
                self.native("framework-config", "--section", target, *flags)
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
        if key == "projects":
            from .project_ui import Projects

            await self.app.push_screen_wait(Projects())
        else:
            await perform(self, key)
