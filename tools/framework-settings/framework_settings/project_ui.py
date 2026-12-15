import asyncio
import subprocess
from pathlib import Path
from typing import ClassVar

from rich.text import Text
from textual import work
from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import HorizontalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, OptionList, Static
from textual.widgets.option_list import Option

from . import projects
from .dialogs import List, Menu, Picker, Review
from .local import Local, active


class Projects(ModalScreen[str]):
    BINDINGS: ClassVar[list[BindingType]] = [
        ("escape", "dismiss", "Close"),
        ("down", "down", "Results"),
        ("ctrl+e", "command('editor')", "Editor"),
        ("ctrl+n", "command('add')", "Add"),
        ("ctrl+f", "search", "Search"),
    ]

    def __init__(self, readonly: bool = False):
        super().__init__()
        self.readonly = readonly
        self.local = Local("projects")
        self.prefs = active()
        self.editors = projects.available(self.prefs)
        self.found: dict[Path, set[str]] = {}
        self.results: list[Path] = []
        self.busy = False

    def compose(self) -> ComposeResult:
        yield Static(
            "Projects     /     Enter to open     ·     Esc to close", classes="heading"
        )
        yield Input(placeholder="Find a project", id="search")
        yield Static(
            "Project                  Editor             Folder", classes="legend"
        )
        yield List(markup=False)
        with HorizontalScroll(classes="buttons", can_focus=False):
            for name, label in (
                ("editor", "Ctrl+E Editor"),
                ("add", "Ctrl+N Add"),
                ("roots", "Search roots"),
                ("forget", "Forget"),
            ):
                yield Button(label, id=name, compact=True)

    def on_mount(self) -> None:
        self.action_search()
        self.action_command("scan")

    def action_search(self) -> None:
        self.query_one(Input).focus()

    def action_down(self) -> None:
        self.query_one(List).focus()

    def preferred(self, path: Path) -> str:
        return projects.preferred(path, self.found[path], self.local.data, self.prefs)

    def on_input_changed(self) -> None:
        query = self.query_one(Input).value.casefold()
        rows = self.query_one(List)
        rows.clear_options()
        self.results = [p for p in self.found if query in str(p).casefold()]
        for path in self.results:
            name = self.preferred(path)
            if name not in self.editors and name != "Choose editor":
                name += " (missing)"
            rows.add_option(Option(Text(f"{path.name[:22]:24} {name:18} {path}")))
        if not self.results:
            rows.add_option(
                Option(
                    "No matches. Add a folder or change search roots.", disabled=True
                )
            )

    def on_input_submitted(self) -> None:
        self.action_command("open")

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.action_command("open")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.action_command(event.button.id or "")

    @work
    async def action_command(self, key: str) -> None:
        if self.busy or (self.readonly and key != "scan"):
            return
        self.busy = True
        try:
            await self.process(key)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            await self.app.push_screen_wait(Review("Project unavailable", str(exc)))
        finally:
            self.busy = False

    async def process(self, key: str) -> None:
        data = self.local.data
        show = self.app.push_screen_wait
        if key in ("add", "roots"):
            name = "roots" if key == "roots" else "manual"
            saved = data.setdefault(
                name, ["~/projects", "~/42"] if name == "roots" else []
            )
            remove = None
            if key == "roots":
                remove = await show(
                    Menu(
                        "Search roots",
                        {"add": "Add root"}
                        | {str(i): "Remove   " + p for i, p in enumerate(saved)},
                    )
                )
                if remove is None:
                    return
            if remove and remove != "add":
                saved.pop(int(remove))
            else:
                folder = await show(Picker("Choose directory", directory=True))
                if not folder:
                    return
                path = str(projects.folder(folder))
                if path not in saved:
                    saved.insert(0, path)
            self.local.save()
        elif key != "scan":
            if not self.results:
                return
            root = self.results[self.query_one(List).highlighted or 0]
            path = str(root)
            exceptions = data.setdefault("exceptions", {})
            if key == "forget":
                if not await show(
                    Review(
                        "Forget project?",
                        path
                        + "\nRemove recent, manual and editor preferences. Files and automatic discovery are unchanged.",
                        "Forget",
                    )
                ):
                    return
                exceptions.pop(path, None)
                for k in ("recent", "manual"):
                    data[k] = [p for p in data.get(k, []) if p != path]
                self.local.save()
            else:
                choice = self.preferred(root)
                if key == "editor" or choice not in self.editors:
                    options = {name: "Once   /   " + name for name in self.editors}
                    options.update(
                        {
                            "save-" + name: "Always for this folder   /   " + name
                            for name in self.editors
                        }
                    )
                    answer = await show(Menu(f"{root.name}   /   {choice}", options))
                    if not answer:
                        return
                    choice = answer.removeprefix("save-")
                    if answer.startswith("save-"):
                        exceptions[path] = choice
                try:
                    await asyncio.to_thread(projects.launch, root, self.editors[choice])
                except ValueError as exc:
                    if not await show(
                        Review("Project environment", str(exc), "Open without direnv")
                    ):
                        return
                    await asyncio.to_thread(
                        projects.launch, root, self.editors[choice], False
                    )
                data["recent"] = [path] + [
                    p for p in data.get("recent", []) if p != path
                ][:19]
                self.local.save()
                self.dismiss("opened")
                return
        self.found = await asyncio.to_thread(projects.discover, data)
        self.query_one(Input).value = ""
        self.on_input_changed()
        self.action_search()
