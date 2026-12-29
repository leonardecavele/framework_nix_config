"""Small, keyboard-accessible Textual screens. No operations run on confirmation alone."""

import os
import shutil
import subprocess
from pathlib import Path
from time import monotonic
from typing import Any, ClassVar

from textual import events
from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import HorizontalScroll, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    DirectoryTree,
    Input,
    Label,
    OptionList,
    Static,
    Switch,
)
from textual.widgets.option_list import Option

from .bindings import conflicts, recorded
from .model import Schema, Values, display
from .operations import Operations

BACK = ("escape,h,q,left", "dismiss", "Back")


class List(OptionList):
    """Printable motions are scoped to lists, never to text or chord input."""

    first_g = 0.0
    row_height = 1
    BINDINGS: ClassVar[list[BindingType]] = [
        ("j", "cursor_down", "Down"),
        ("l,right", "select", "Open"),
        ("ctrl+d", "jump(1)", "Half down"),
        ("ctrl+u", "jump(-1)", "Half up"),
        ("n", "match(1)", "Next"),
        ("N", "match(-1)", "Previous"),
        ("G", "last", "Last"),
        ("k", "cursor_up", "Up"),
    ]

    def on_key(self, event: events.Key) -> None:
        now = monotonic()
        if event.key == "g" and now - self.first_g < 0.8:
            self.action_first()
            self.first_g = 0.0
        else:
            self.first_g = now if event.key == "g" else 0.0

    def action_jump(self, direction: int) -> None:
        if self.highlighted is not None:
            self.highlighted = max(
                0,
                min(
                    self.option_count - 1,
                    self.highlighted
                    + direction
                    * max(1, self.content_size.height // (2 * self.row_height)),
                ),
            )

    def action_match(self, direction: int) -> None:
        if self.highlighted is not None and self.option_count:
            self.highlighted = (self.highlighted + direction) % self.option_count


class Files(DirectoryTree):
    BINDINGS: ClassVar[list[BindingType]] = [
        ("j", "cursor_down", "Down"),
        ("k", "cursor_up", "Up"),
        ("h", "cursor_parent", "Parent"),
        ("l", "select_cursor", "Open"),
        ("g", "edge(0)", "Top"),
        ("G", "edge(1)", "Bottom"),
        ("ctrl+d", "jump(1)", "Half down"),
        ("ctrl+u", "jump(-1)", "Half up"),
    ]

    def action_jump(self, direction: int) -> None:
        line = self.cursor_line + direction * max(1, self.content_size.height // 2)
        self.move_cursor_to_line(max(0, min(self.last_line, line)))

    def action_edge(self, last: int) -> None:
        self.move_cursor_to_line(self.last_line if last else 0)


class Menu(ModalScreen[str]):
    BINDINGS: ClassVar[list[BindingType]] = [BACK]

    def __init__(self, title: str, items: dict[str, str]):
        super().__init__()
        self.heading = title
        self.items = items

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.heading, classes="heading", markup=False)
            yield List(*(Option(v, id=k) for k, v in self.items.items()), markup=False)
            yield Button("Cancel", id="cancel", compact=True)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option_id)

    def on_button_pressed(self) -> None:
        self.dismiss()


class Review(ModalScreen[str]):
    BINDINGS: ClassVar[list[BindingType]] = [
        ("escape,q,h", "dismiss", "Back"),
        ("j,down", "move(1)", "Down"),
        ("k,up", "move(-1)", "Up"),
        ("ctrl+d", "move(2)", "Half down"),
        ("ctrl+u", "move(-2)", "Half up"),
        ("g,home", "edge(0)", "Top"),
        ("G,end", "edge(1)", "Bottom"),
        ("l,right", "app.focus_next", "Next"),
        ("left", "app.focus_previous", "Previous"),
    ]

    def __init__(
        self,
        title: str,
        body: str,
        confirm: str = "",
        prompt: str | None = None,
        secondary: str = "",
    ):
        super().__init__()
        self.secondary = secondary
        self.heading, self.body, self.confirm, self.prompt = (
            title,
            body,
            confirm,
            prompt,
        )

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.heading, classes="heading", markup=False)
            with VerticalScroll(id="review", can_focus=False):
                yield Static(self.body, markup=False)
            if self.prompt is not None:
                yield Input(self.prompt, id="subject", placeholder="Enter a value")
            with HorizontalScroll(classes="buttons", can_focus=False):
                yield Button(
                    "Cancel" if self.confirm else "Close", id="cancel", compact=True
                )
                if self.secondary:
                    yield Button(self.secondary, id="secondary", compact=True)
                if self.confirm:
                    yield Button(
                        self.confirm, id="confirm", variant="primary", compact=True
                    )

    def on_mount(self) -> None:
        self.query_one("#subject" if self.prompt is not None else "#cancel").focus()

    def action_move(self, step: int) -> None:
        view = self.query_one("#review", VerticalScroll)
        distance = (
            step if abs(step) == 1 else step * max(1, view.content_size.height // 4)
        )
        view.scroll_relative(y=distance, animate=False)

    def action_edge(self, last: int) -> None:
        view = self.query_one("#review", VerticalScroll)
        view.scroll_to(y=view.max_scroll_y if last else 0, animate=False)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        else:
            self.dismiss(
                "secondary"
                if event.button.id == "secondary"
                else "yes"
                if self.prompt is None
                else self.query_one(Input).value
            )


class Picker(ModalScreen[Path]):
    BINDINGS: ClassVar[list[BindingType]] = [BACK]

    def __init__(self, title: str, directory: bool = False):
        super().__init__()
        self.heading = title
        self.directory = directory

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.heading, classes="heading", markup=False)
            yield Files(Path.home())
            yield Input(str(Path.home()) + "/", placeholder="Absolute local path")
            with HorizontalScroll(classes="buttons", can_focus=False):
                yield Button("Cancel", id="cancel", compact=True)
                yield Button("Select", id="select", variant="primary", compact=True)

    def on_directory_tree_file_selected(
        self, event: DirectoryTree.FileSelected
    ) -> None:
        self.query_one(Input).value = str(event.path)

    def on_directory_tree_directory_selected(
        self, event: DirectoryTree.DirectorySelected
    ) -> None:
        if self.directory:
            self.query_one(Input).value = str(event.path)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        else:
            self.on_input_submitted()

    def on_input_submitted(self) -> None:
        path = Path(self.query_one(Input).value).expanduser()
        if path.is_absolute() and (path.is_file() or self.directory and path.is_dir()):
            self.dismiss(path)
        else:
            self.notify("Choose an existing absolute local path", severity="error")


class Record(ModalScreen[str]):
    def __init__(self, application: str):
        super().__init__()
        self.application = application

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label("Press a combination · Esc cancels", classes="heading")
            yield Static(
                "Some shortcuts are intercepted by the host or terminal. Use manual input for sequences."
            )
            yield Button("Cancel", compact=True)

    def on_button_pressed(self) -> None:
        self.dismiss()

    def on_key(self, event: events.Key) -> None:
        event.stop()
        event.prevent_default()
        if event.key == "escape":
            self.dismiss()
            return
        try:
            self.dismiss(recorded(self.application, event.key))
        except ValueError as exc:
            self.notify(str(exc), severity="warning")


class Edit(ModalScreen[Any]):
    BINDINGS: ClassVar[list[BindingType]] = [BACK]

    def __init__(
        self, schema: Schema, key: str, current: Any, values: Values | None = None
    ):
        super().__init__()
        self.schema, self.key, self.current = schema, key, current
        self.spec = schema.fields[key]
        self.kind = self.spec["type"]
        self.values = values
        self.set_class(self.kind == "binding", "binding")

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.spec["title"], classes="heading", markup=False)
            yield Static(
                self.key + "   ·   Default  " + display(self.spec["default"]),
                markup=False,
            )
            if "help" in self.spec:
                yield Static(self.spec["help"], markup=False)
            if self.kind == "boolean":
                yield Switch(self.current, animate=False)
            elif self.kind in ("choice", "wallpaper"):
                if self.kind == "wallpaper":
                    options = {"mars-express": "Mars Express"}
                    for p in sorted(self.schema.local.glob("local-*")):
                        if not (p / "theme.txt").exists():
                            options[p.name] = "Local · " + p.name[6:20]
                    options.setdefault(self.current, "Missing local asset")
                else:
                    options = {x: x for x in self.spec["choices"]}
                yield List(
                    *(Option(v, id=k) for k, v in options.items()),
                    id="choice",
                    markup=False,
                )
            else:
                value = str(self.current)
                if self.kind == "binding":
                    value = ", ".join(self.current)
                    yield Static("Current   " + display(self.current), markup=False)
                    yield Static(
                        f"{self.spec['app']} · {self.spec['category']} · {self.spec['mode']}   |   Separate alternatives with commas. Clear to unbind.",
                        markup=False,
                    )
                if "min" in self.spec:
                    yield Static(f"Range   {self.spec['min']} – {self.spec['max']}")
                yield Input(
                    value,
                    id="value",
                    placeholder="Unbound" if self.kind == "binding" else "",
                )
            yield Static("", id="problem", markup=False)
            with HorizontalScroll(classes="buttons", can_focus=False):
                yield Button("Cancel", id="cancel", compact=True)
                if self.kind == "binding":
                    yield Button("Record", id="record", compact=True)
                    yield Button("Add key", id="append", compact=True)
                yield Button("Set", id="set", variant="primary", compact=True)

    def on_mount(self) -> None:
        if self.kind in ("choice", "wallpaper"):
            options = self.query_one(List)
            options.highlighted = options.get_option_index(self.current)
            options.scroll_to_highlight()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.on_input_submitted()

    def on_input_changed(self, event: Input.Changed) -> None:
        if self.kind != "binding" or not self.values:
            return
        try:
            keys = [k.strip() for k in event.value.split(",") if k.strip()]
            self.schema.check(self.key, keys)
            issues = conflicts(self.schema.fields, self.values | {self.key: keys})
            message = next(
                (msg for key, _, msg in issues if self.key == key or self.key in msg),
                "No known conflict",
            )
        except ValueError as exc:
            message = str(exc)
        problem = self.query_one("#problem", Static)
        problem.set_class(message == "No known conflict", "valid")
        problem.update(message)

    def capture(self, append: bool) -> None:
        def update(key: str | None) -> None:
            if key:
                field = self.query_one(Input)
                keys = [k.strip() for k in field.value.split(",") if k.strip()]
                field.value = ", ".join([*keys, key] if append else [key, *keys[1:]])
                field.focus()

        self.app.push_screen(Record(self.spec["app"]), update)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        match event.button.id:
            case "cancel":
                self.dismiss()
            case "record" | "append":
                self.capture(event.button.id == "append")
            case "set":
                self.on_input_submitted()

    def on_input_submitted(self) -> None:
        try:
            value: Any
            if self.kind == "boolean":
                value = self.query_one(Switch).value
            elif self.kind in ("choice", "wallpaper"):
                options = self.query_one(List)
                if options.highlighted is None:
                    return
                value = options.get_option_at_index(options.highlighted).id
            else:
                text = self.query_one(Input).value
                if self.kind == "integer":
                    value = int(text)
                elif self.kind == "number":
                    value = float(text)
                elif self.kind == "binding":
                    value = [k.strip() for k in text.split(",") if k.strip()]
                else:
                    value = text
            self.schema.check(self.key, value)
            self.dismiss(value)
        except ValueError as exc:
            self.query_one("#problem", Static).update(str(exc))


class Progress(ModalScreen[None]):
    def __init__(self, ops: Operations):
        super().__init__()
        self.ops = ops

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label("Working · full log saved to private state", classes="heading")
            yield Static("Checking preferences…", id="live", markup=False)

    def on_mount(self) -> None:
        self.set_interval(0.35, self.tick)

    def tick(self) -> None:
        log = self.ops.log
        if log is None:
            return
        try:
            with log.open("rb") as stream:
                size = stream.seek(0, os.SEEK_END)
                stream.seek(max(0, size - 4096))
                lines = stream.read(4096).decode(errors="replace").splitlines()
        except OSError:
            # A missing log must not interrupt the operation being monitored.
            return
        self.query_one("#live", Static).update(
            "\n".join(line[:100] for line in lines[-10:])
        )


class Controls(ModalScreen[str]):
    async def review(
        self, title: str, body: str, confirm: str = "", prompt: str | None = None
    ) -> str | None:
        return await self.app.push_screen_wait(Review(title, body, confirm, prompt))

    async def choose(self, title: str, items: dict[str, str]) -> str | None:
        if not items:
            await self.review(title, "Nothing available in this session.")
            return None
        return await self.app.push_screen_wait(Menu(title, items))

    async def credentials(
        self, title: str, fields: dict[str, tuple[str, str]]
    ) -> dict[str, str] | None:
        from .backup_ui import Credentials

        return await self.app.push_screen_wait(Credentials(title, fields))

    async def folder(self, title: str) -> Path | None:
        return await self.app.push_screen_wait(Picker(title, directory=True))

    def native(self, *args: str) -> None:
        if not shutil.which(args[0]):
            raise ValueError(f"{args[0]} is not installed")
        with self.app.suspend():
            result = subprocess.run(args, check=False)
        if result.returncode:
            raise ValueError(f"{args[0]} exited with status {result.returncode}")
