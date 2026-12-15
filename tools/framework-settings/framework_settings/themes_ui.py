"""Offline chooser. Only small bundled GRUB captures reach the terminal protocol."""

import asyncio
import base64
import os
import re
import secrets
import sys
from pathlib import Path
from typing import ClassVar

from PIL import Image
from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, OptionList, Static
from textual.widgets.option_list import Option

from .dialogs import List, Review
from .resources import LOCAL, verify
from .storage import Session

THEME = "bootloader.theme"


def thumbnail(slug: str, layout: str) -> Path | None:
    if slug == "particle" and layout == "window":
        slug = "window"
    if re.fullmatch("[a-z0-9-]+", slug):
        path = Path(__file__).with_name("previews") / (slug + ".png")
        if path.is_file():
            return path
    return None


def blocks(path: Path, cols: int, rows: int) -> Text:
    with Image.open(path) as source:
        pixels = source.convert("RGB").resize((cols, rows * 2))
    data = pixels.tobytes()
    text = Text(no_wrap=True)
    for y in range(rows):
        if y:
            text.append("\n")
        for x in range(cols):
            fg = (2 * y * cols + x) * 3
            bg = fg + 3 * cols
            text.append(
                "▀", f"#{data[fg : fg + 3].hex()} on #{data[bg : bg + 3].hex()}"
            )
    return text


def image_command(
    identifier: int, path: Path, x: int, y: int, cols: int, rows: int
) -> bytes:
    data = base64.b64encode(path.read_bytes())
    # Save the cursor and use quiet direct transmission, including through Zellij.
    parts = [f"\0337\033[{y + 1};{x + 1}H".encode()]
    spec = f"a=T,f=100,t=d,i={identifier},c={cols},r={rows},q=2,C=1,"
    for start in range(0, len(data), 4096):
        end = start + 4096
        parts.extend(
            [
                f"\033_G{spec}m={int(end < len(data))};".encode(),
                data[start:end],
                b"\033\\",
            ]
        )
        spec = "q=2,"
    return b"".join(parts) + b"\0338"


class ThemePicker(ModalScreen[str]):
    BINDINGS: ClassVar[list[BindingType]] = [
        ("escape,h,q,left", "back", "Back"),
        ("slash", "filter", "Find theme"),
        ("i", "image", "Toggle image"),
        ("f6", "inspect", "Local layout"),
    ]

    def __init__(self, session: Session, embedded: bool):
        super().__init__()
        self.s = session
        self.catalog = session.schema.themes
        self.current = session.values[THEME]
        self.ids = list(self.catalog)
        for folder in sorted(session.schema.local.glob("local-*")):
            if LOCAL.fullmatch(folder.name) and (folder / "theme.txt").is_file():
                self.ids.append(folder.name)
        if self.current not in self.ids:
            self.ids.append(self.current)
        self.identifier = secrets.randbelow(2**30) + 1
        self.can_draw = bool(
            not embedded
            and not os.getenv("NVIM")
            and not os.getenv("TMUX")
            and os.getenv("KITTY_WINDOW_ID")
            and sys.__stdout__ is not None
            and sys.__stdout__.isatty()
            and (os.getenv("TERM") == "xterm-kitty" or os.getenv("ZELLIJ"))
        )
        self.graphics = self.can_draw
        self.visible_image = False

    def compose(self) -> ComposeResult:
        with Vertical(id="themes"):
            yield Static(
                "Framework Settings    /    Boot menu    /    GRUB theme",
                classes="heading",
            )
            with Horizontal(id="heading"):
                yield Static("Select a theme    ·    Enter to choose", id="crumb")
                yield Input(
                    placeholder="/  Filter themes or authors", id="theme-search"
                )
            with Horizontal(id="theme-compare"):
                with Vertical(id="theme-list"):
                    yield Static("", classes="legend")
                    yield List(id="theme-options", markup=False)
                with Vertical(id="theme-side"):
                    yield Static("", id="theme-title", markup=False)
                    yield Static("", id="picture", markup=False)
                    yield Static("", id="theme-notes", markup=False)
            yield Static("", id="theme-status", markup=False)
            with Horizontal(classes="buttons"):
                yield Button("Back", id="back", compact=True)
                if self.can_draw:
                    yield Button("Image / text  i", id="image", compact=True)
                yield Button("View layout", id="inspect", compact=True)
                if not self.s.readonly:
                    yield Button("Use theme", id="use", variant="primary", compact=True)

    def label(self, slug: str) -> str:
        return (
            self.catalog.get(slug, {})
            .get("name", "Local " + slug[6:16])
            .removesuffix(" GRUB Theme")
        )

    def selection(self) -> str:
        options = self.query_one(List)
        return (
            options.get_option_at_index(options.highlighted).id or ""
            if options.highlighted is not None
            else ""
        )

    def on_mount(self) -> None:
        self.query_one(List).focus()
        self.call_after_refresh(self.populate)

    def on_resize(self, event: events.Resize) -> None:
        self.set_class(event.size.width < 76 or event.size.height < 17, "small-theme")
        if self.is_mounted:
            self.call_after_refresh(self.populate)

    def populate(self) -> None:
        if not self.is_mounted:
            return
        old = self.selection() or self.current
        words = self.query_one(Input).value.casefold().split()
        options = self.query_one(List)
        width = max(24, options.size.width - 4)
        options.row_height = (
            2 if self.size.height >= 33 and self.size.width >= 95 else 1
        )

        def line(title: str, author: str, state: str) -> Text:
            result = Text(no_wrap=True, overflow="ellipsis")
            for item, size in [
                (title, width - width // 4 - 10),
                (author, width // 4),
                (state, 10),
            ]:
                part = Text(item)
                part.truncate(size - 1, overflow="ellipsis", pad=True)
                result.append_text(part).append(" ")
            return result

        self.query_one(".legend", Static).update(line("Theme", "Author", "Status"))
        entries = []
        for slug in self.ids:
            author = self.catalog.get(slug, {}).get("author", "Local")
            if not all(
                word in f"{slug} {self.label(slug)} {author}".casefold()
                for word in words
            ):
                continue
            status = ""
            if self.s.active and self.s.active[THEME] == slug:
                status = "In use"
            if self.s.scheduled and self.s.scheduled[THEME] == slug:
                status = "Next boot"
            if slug == self.current and slug != self.s.saved[THEME]:
                status = "Draft"
            elif slug == self.s.saved[THEME] and not status:
                status = "Saved"
            prompt = line(self.label(slug), author, status)
            if options.row_height == 2:
                prompt.append("\n ")
            entries.append(Option(prompt, id=slug))
        options.clear_options().add_options(entries)
        if entries:
            options.highlighted = next(
                (i for i, o in enumerate(entries) if o.id == old), 0
            )
            options.scroll_to_highlight()
        states = [
            ("In use", self.s.active),
            ("Saved", self.s.saved),
            ("Draft", self.s.values),
        ]
        if self.s.scheduled:
            states.append(("Next boot", self.s.scheduled))
        self.query_one("#theme-status", Static).update(
            "    ".join(
                k + "  " + (self.label(v[THEME]) if v else "Unknown") for k, v in states
            )
        )
        self.describe()

    def on_input_changed(self) -> None:
        self.populate()

    def on_input_submitted(self) -> None:
        self.query_one(List).focus()

    def action_filter(self) -> None:
        self.query_one(Input).focus()

    def action_back(self) -> None:
        field = self.query_one(Input)
        if field.has_focus or field.value:
            field.value = ""
            self.query_one(List).focus()
        else:
            self.dismiss()

    def on_option_list_option_highlighted(self) -> None:
        self.describe()

    def describe(self) -> None:
        slug = self.selection()
        meta = self.catalog.get(slug, {})
        title = (
            self.label(slug) + "   /   " + meta.get("author", "Local import")
            if slug
            else "No matches"
        )
        self.query_one("#inspect").display = bool(LOCAL.fullmatch(slug))
        self.query_one("#theme-title", Static).update(title)
        text = (
            f"Local capture   ·   1920 × 1080\n{meta['notes']}\n{meta['license']}   ·   {meta['version'][:12]}\n{meta['source']}"
            if meta
            else "Local import. Its layout has no verified capture."
            if slug
            else "Try another name or author."
        )
        self.query_one("#theme-notes", Static).update(text)
        self.call_after_refresh(self.draw)

    def clear_image(self) -> None:
        if self.visible_image and sys.__stdout__ is not None:
            stream = sys.__stdout__.buffer
            stream.write(f"\033_Ga=d,d=I,i={self.identifier},q=2;\033\\".encode())
            stream.flush()
            self.visible_image = False

    def on_unmount(self) -> None:
        self.clear_image()

    def draw(self) -> None:
        if not self.is_mounted or self.app.screen != self:
            return
        self.clear_image()
        widget = self.query_one("#picture", Static)
        path = thumbnail(self.selection(), self.s.values["bootloader.particle"])
        box = widget.content_region
        rows = min(box.height, round(box.width * 9 / 32))
        cols = min(box.width, round(rows * 32 / 9))
        if not path or rows < 3 or self.has_class("small-theme"):
            widget.update("")
            return
        try:
            if self.graphics and sys.__stdout__ is not None:
                widget.update("")
                stream = sys.__stdout__.buffer
                stream.write(
                    image_command(self.identifier, path, box.x, box.y, cols, rows)
                )
                stream.flush()
                self.visible_image = True
            else:
                widget.update(blocks(path, cols, rows))
        except (OSError, ValueError):
            widget.update("Preview unavailable")

    async def action_inspect(self) -> None:
        slug = self.selection()
        if not LOCAL.fullmatch(slug):
            return
        try:
            files = await asyncio.to_thread(
                verify, self.s.schema.local / slug, slug, "theme"
            )
            body = files["theme.txt"].decode()
        except (OSError, ValueError) as exc:
            body = str(exc)
        self.app.push_screen(Review("Local GRUB layout", body))

    def action_image(self) -> None:
        self.graphics = self.can_draw and not self.graphics
        self.draw()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "back":
            self.dismiss()
        elif event.button.id == "inspect":
            await self.action_inspect()
        elif event.button.id == "image":
            self.action_image()
        else:
            self.choose()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.choose()

    def choose(self) -> None:
        if self.selection() and not self.s.readonly:
            self.dismiss(self.selection())
