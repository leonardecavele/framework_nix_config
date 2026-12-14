"""Small, keyboard-accessible Textual screens. No operations run on confirmation alone."""

from pathlib import Path
from typing import Any, ClassVar

from textual import events
from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    DirectoryTree,
    Input,
    Label,
    OptionList,
    Select,
    Static,
    Switch,
)
from textual.widgets.option_list import Option

from .bindings import recorded
from .model import Schema, display
from .operations import Operations


class List(OptionList):
    BINDINGS: ClassVar[list[BindingType]] = [
        ("j", "cursor_down", "Down"),
        ("k", "cursor_up", "Up"),
    ]


class Menu(ModalScreen[str]):
    BINDINGS: ClassVar[list[BindingType]] = [("escape", "dismiss", "Cancel")]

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
    BINDINGS: ClassVar[list[BindingType]] = [("escape", "dismiss", "Cancel")]

    def __init__(
        self, title: str, body: str, confirm: str = "", prompt: str | None = None
    ):
        super().__init__()
        self.heading, self.body, self.confirm, self.prompt = (
            title,
            body,
            confirm,
            prompt,
        )

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.heading, classes="heading", markup=False)
            with VerticalScroll(id="review"):
                yield Static(self.body, markup=False)
            if self.prompt is not None:
                yield Input(self.prompt, id="subject", placeholder="Enter a value")
            with Horizontal(classes="buttons"):
                yield Button(
                    "Cancel" if self.confirm else "Close", id="cancel", compact=True
                )
                if self.confirm:
                    yield Button(
                        self.confirm, id="confirm", variant="primary", compact=True
                    )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss()
        else:
            self.dismiss("yes" if self.prompt is None else self.query_one(Input).value)


class Picker(ModalScreen[Path]):
    BINDINGS: ClassVar[list[BindingType]] = [("escape", "dismiss", "Cancel")]

    def __init__(self, title: str, directory: bool = False):
        super().__init__()
        self.heading = title
        self.directory = directory

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.heading, classes="heading", markup=False)
            yield DirectoryTree(Path.home())
            yield Input(str(Path.home()) + "/", placeholder="Absolute local path")
            with Horizontal(classes="buttons"):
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
    BINDINGS: ClassVar[list[BindingType]] = [("escape", "dismiss", "Cancel")]

    def __init__(self, schema: Schema, key: str, current: Any):
        super().__init__()
        self.schema, self.key, self.current = schema, key, current
        self.spec = schema.fields[key]
        self.kind = self.spec["type"]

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
            elif self.kind in ("choice", "theme", "wallpaper"):
                if self.kind == "theme":
                    options = {
                        name: spec["name"] for name, spec in self.schema.themes.items()
                    }
                elif self.kind == "wallpaper":
                    options = {"mars-express": "Mars Express"}
                else:
                    options = {x: x for x in self.spec["choices"]}
                if self.kind != "choice":
                    for p in self.schema.local.glob("local-*"):
                        if (p / "theme.txt").exists() == (self.kind == "theme"):
                            options[p.name] = "Local · " + p.name[6:20]
                    options.setdefault(self.current, "Missing local asset")
                yield Select(
                    [(label, key) for key, label in options.items()],
                    allow_blank=False,
                    value=self.current,
                    id="choice",
                )
                if self.kind == "theme":
                    yield Static("", id="themeinfo", markup=False)
            else:
                value = str(self.current)
                if self.kind == "binding":
                    value = ", ".join(self.current)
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
            with Horizontal(classes="buttons"):
                yield Button("Cancel", id="cancel", compact=True)
                if self.kind == "binding":
                    yield Button("Record", id="record", compact=True)
                    yield Button("Add key", id="append", compact=True)
                yield Button("Set", id="set", variant="primary", compact=True)

    def on_select_changed(self, event: Select.Changed) -> None:
        if self.kind == "theme" and isinstance(event.value, str):
            theme = self.schema.themes.get(event.value)
            self.query_one("#themeinfo", Static).update(
                f"{theme['author']} · {theme['license']} · {theme['version']}\n{theme['notes']}\n{theme['source']}"
                if theme
                else "Local import · back up separately"
            )

    def capture(self, append: bool) -> None:
        def update(key: str | None) -> None:
            if key:
                field = self.query_one(Input)
                field.value = (
                    field.value + ", " + key if append and field.value else key
                )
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
            elif self.kind in ("choice", "theme", "wallpaper"):
                value = self.query_one(Select).value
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
        if self.ops.log and self.ops.log.exists():
            with self.ops.log.open("rb") as stream:
                stream.seek(max(0, self.ops.log.stat().st_size - 4096))
                lines = stream.read().decode(errors="replace").splitlines()
            self.query_one("#live", Static).update(
                "\n".join(line[:100] for line in lines[-10:])
            )
