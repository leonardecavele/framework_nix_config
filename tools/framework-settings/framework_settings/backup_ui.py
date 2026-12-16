"""Terminal prompt for secrets. All backup decisions live in backup_actions."""

from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import HorizontalScroll, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static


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
