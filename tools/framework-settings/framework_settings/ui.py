"""Settings browser and explicit command dispatch."""

import asyncio
import subprocess
from pathlib import Path
from typing import ClassVar

from rich.text import Text
from textual import events, work
from textual.app import App, ComposeResult
from textual.binding import BindingType
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, Label, OptionList, Static
from textual.widgets.option_list import Option

from . import resources
from .dialogs import Edit, List, Menu, Picker, Progress, Review
from .model import Values, changes, display
from .operations import Operations, info
from .storage import LIMIT, Session
from .vcs import Git

OPERATIONS = {
    "save": "Save",
    "build": "Build only",
    "switch": "Build & Apply",
    "boot": "Apply on next boot",
    "rollback": "Roll back the system",
    "update": "Sync pinned Nixpkgs channel",
}
WARNINGS = {
    "switch": "Live activation can end Sway, Kitty, Zellij and Neovim. Prefer next boot for desktop changes.",
    "boot": "Updates the boot menu and system profile. Leaves the running session in place.",
    "build": "Save and build in a temporary directory. No activation.",
    "save": "Save preferences to the clone without building.",
    "rollback": "Switch to the previous system profile now. The session may close. Preferences on disk stay unchanged.",
    "update": "Replace the root nixos channel subscription with the exact repository pin and refresh it. No upgrade or activation.",
}


def summary(old: Values, new: Values) -> str:
    return (
        "\n".join(
            f"{key}    {display(old.get(key, '?'))}  →  {display(v)}"
            for key, v in changes(old, new).items()
        )
        or "No differences"
    )


class Settings(App[None]):
    TITLE = "Framework Settings"
    ENABLE_COMMAND_PALETTE = False
    BINDINGS: ClassVar[list[BindingType]] = [
        ("ctrl+f,slash", "search", "Search"),
        ("f2", "execute('save')", "Save"),
        ("f3", "execute('menu')", "Actions"),
        ("f4", "execute('filter')", "Filter"),
        ("f6", "execute('preview')", "Preview"),
        ("f8", "execute('build')", "Build"),
        ("escape", "leave_search", "Back"),
        ("q", "quit", "Quit"),
    ]
    CSS = """
    Screen {background: #f5f6fa; color: #233347;}
    #top {height: 2; padding: 0 2; background: #e5eaf2; color: #18395d; text-style: bold; content-align: left middle;}
    #main {height: 1fr;}
    #nav {width: 21; background: #eef1f6; padding: 0 1;}
    #content {padding: 0 1; background: white;}
    #search {height: 3; margin: 0; background: #f5f7fb;}
    #crumb {height: 1; margin: 0 1; color: #254977; text-style: bold;}
    #rows {height: 1fr; background: white; padding: 0 1;}
    OptionList {border: none; color: #25364a; background: white; padding: 0;}
    OptionList:focus {border: none;}
    OptionList > .option-list--option-highlighted {background: #d7e5f6; color: #17345a; text-style: bold;}
    OptionList:focus > .option-list--option-highlighted {background: #25578e; color: #ffffff;}
    OptionList > .option-list--option-hover {background: #e3edf8; color: #18395d;}
    #detail {height: 5; padding: 0 1; background: #edf2f9; color: #243f60;}
    #status {height: 1; padding-left: 1; color: #6a3b15; background: #fff3dc;}
    #bar, .buttons {height: 1; background: #e4e9f2;}
    Button {min-width: 7; margin-right: 1; color: #17375e;}
    Button.-primary {background: #25578e; color: white;}
    Button:focus {text-style: bold underline;}
    ModalScreen {align: center middle; background: #102847 35%;}
    .dialog {width: 82; max-width: 96%; height: auto; max-height: 96%; padding: 1 2; background: white; border: solid #6686af; overflow-y: auto;}
    .heading {height: auto; color: #194879; text-style: bold; margin-bottom: 1;}
    .buttons {margin-top: 1; background: white; height: auto;}
    Menu .dialog, Picker .dialog, Review .dialog {height: 86%;}
    #review {height: 1fr;}
    #themeinfo {height: auto; margin: 1 0; color: #254977;}
    #problem {color: #972e29; height: auto;}
    .compact #nav {width: 15; padding: 0;}
    .compact #top {height: 1; padding: 0 1;}
    .compact #content {padding: 0;}
    .compact #detail {height: 4; overflow-y: auto;}
    .tiny #bar #preview, .tiny #bar #reset {display: none;}
    .tiny #status {height: auto; max-height: 2;}
    .compact #bar Button {min-width: 5; margin: 0;}
    """

    def __init__(
        self,
        session: Session,
        section: str = "general",
        app: str = "",
        embedded: bool = False,
    ):
        super().__init__()
        self.theme = "textual-light"
        self.animation_level = "none"
        self.s = session
        self.schema = session.schema
        self.section = section
        self.app_filter = app
        self.category = ""
        self.modified = False
        self.advanced = False
        self.git = Git(session)
        self.ops = Operations(
            session, lambda: self.call_from_thread(self.authenticate), embedded
        )
        self.busy = False
        self.rows: list[str] = []
        self.issues = self.schema.issues(session.values)
        self.banner = (
            "Read only"
            if session.readonly
            else "Enter to edit    / Search    F4 Filters    F6 Preview    q Quit"
        )

    def compose(self) -> ComposeResult:
        yield Static("Framework Settings", id="top", markup=False)
        with Horizontal(id="main"):
            yield List(
                *(Option(x.title(), id=x) for x in self.schema.sections), id="nav"
            )
            with Vertical(id="content"):
                yield Input(
                    placeholder="Search all settings and shortcuts   /", id="search"
                )
                yield Label("", id="crumb", markup=False)
                yield List(id="rows", markup=False)
                yield Static("", id="detail", markup=False)
        yield Static(self.banner, id="status", markup=False)
        with Horizontal(id="bar"):
            yield Button("Actions F3", id="menu", variant="primary", compact=True)
            yield Button("Filter F4", id="filter", compact=True)
            yield Button("Preview", id="preview", compact=True)
            if not self.s.readonly:
                yield Button("Reset", id="reset", compact=True)
                yield Button("Save F2", id="save", compact=True)
                yield Button("Build F8", id="build", compact=True)
            yield Button("Quit", id="quit", compact=True)

    def on_mount(self) -> None:
        self.query_one("#nav", List).highlighted = self.schema.sections.index(
            self.section
        )
        self.populate()
        self.query_one("#rows").focus()
        if self.s.drafts() and not self.s.readonly:
            self.notice(
                "A recovery draft exists. Open Actions → Recover draft to inspect it."
            )

    def on_resize(self, event: events.Resize) -> None:
        self.set_class(event.size.width < 70, "tiny")
        self.set_class(event.size.width < 78 or event.size.height < 22, "compact")
        if self.is_mounted and self.query("#rows"):
            self.call_after_refresh(self.populate)

    def notice(self, message: str) -> None:
        self.query_one("#status", Static).update(message)

    def populate(self, prefer: str = "") -> None:
        rows = self.query_one("#rows", List)
        old = prefer or self.selected()
        query = self.query_one("#search", Input).value.strip()
        self.rows = self.schema.select(
            self.s.values,
            self.section,
            query,
            self.app_filter,
            self.category,
            self.modified,
            self.advanced,
        )
        s = self.s
        unsaved = changes(s.saved, s.values)
        pending = changes(s.active, s.saved) if s.active is not None else {}
        applied = (
            f"{len(pending)} pending" if s.active is not None else "active unknown"
        )
        self.query_one("#top", Static).update(
            ("Settings" if self.has_class("compact") else "Framework Settings")
            + f" · {len(unsaved)} unsaved · {applied}"
            + (" · Profile differs" if s.profile_target else "")
            + (" · Read only" if s.readonly else "")
        )
        crumbs = [
            "Search" if query else self.section.title(),
            self.app_filter,
            self.category,
            "Modified" if self.modified else "",
            "Advanced" if self.advanced else "",
            str(len(self.rows)),
        ]
        self.query_one("#crumb", Label).update("   /   ".join(filter(None, crumbs)))
        options = []
        width = max(10, min(42, (self.size.width - 22) // 2))
        for key in self.rows:
            spec = self.schema.fields[key]
            label = (spec.get("app", "") + "  " + spec["title"]).strip()
            mark = (
                "!"
                if any(i.key == key for i in self.issues)
                else "*"
                if key in unsaved
                else "+"
                if key in pending
                else " "
            )
            value = display(s.values[key])
            if spec["type"] == "theme":
                value = self.schema.themes.get(value, {}).get("name", value)
            line = Text(
                f"{mark} {label[:width]:<{width}}  {value}",
                no_wrap=True,
                overflow="ellipsis",
            )
            options.append(Option(line, id=key))
        if self.section == "system" and not query and not self.modified:
            menu = self.menu()
            for action in (
                "info",
                "changes",
                "logs",
                "build",
                "switch",
                "boot",
                "rollback",
                "update",
            ):
                if action in menu:
                    self.rows.append(":" + action)
                    options.append(Option("  " + menu[action] + "…", id=":" + action))
        rows.clear_options().add_options(options)
        if self.rows:
            rows.highlighted = self.rows.index(old) if old in self.rows else 0
            rows.scroll_to_highlight()
        self.detail()

    def selected(self) -> str:
        idx = self.query_one("#rows", List).highlighted
        return self.rows[idx] if idx is not None and idx < len(self.rows) else ""

    def detail(self) -> str:
        key = self.selected()
        body = "No matches. Clear filters with F4."
        if key.startswith(":"):
            body = WARNINGS.get(
                key[1:], "Read only · inspect this system without making changes."
            )
        elif key:
            spec = self.schema.fields[key]
            value = self.s.values[key]
            kind = spec["type"]
            context = spec.get("help", spec["title"])
            if kind == "binding":
                context = (
                    f"{spec['app']} / {spec['category']} / {spec['mode']}    {spec['title']}"
                    + (
                        " · Native, read only"
                        if spec.get("native")
                        else " · First key, then alternatives"
                    )
                )
            elif kind == "theme" and value in self.schema.themes:
                context = self.schema.themes[value]["notes"]
            elif "min" in spec:
                context += f" ({spec['min']}–{spec['max']})"
            active = display(self.s.active[key]) if self.s.active else "unknown"
            profile = ""
            if self.s.profile_target:
                profile = "    Profile  " + (
                    display(self.s.scheduled[key]) if self.s.scheduled else "unknown"
                )
            details = [
                str(i) for i in self.issues if i.key == key or key + " " in i.message
            ]
            body = (
                f"{key}   ·   {display(value)}\nDefault  {display(spec['default'])}    Saved  {display(self.s.saved[key])}    Active  {active}{profile}\n"
                + ("\n".join(details) or context)
            )
        self.query_one("#detail", Static).update(body)
        return body

    def on_option_list_option_highlighted(
        self, event: OptionList.OptionHighlighted
    ) -> None:
        if event.option_list.id == "rows":
            self.detail()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option_list.id == "nav" and event.option_id:
            self.section = event.option_id
            self.app_filter = self.category = ""
            self.query_one("#search", Input).value = ""
            self.populate()
            self.query_one("#rows").focus()
        elif event.option_list.id == "rows":
            self.action_execute("edit")

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search":
            self.populate()

    def on_input_submitted(self) -> None:
        self.query_one("#rows").focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.action_execute(event.button.id or "")

    def action_search(self) -> None:
        if len(self.screen_stack) == 1:
            self.app_filter = self.category = ""
            self.query_one("#search", Input).focus()
            self.populate()

    def action_leave_search(self) -> None:
        field = self.query_one("#search", Input)
        if field.value or field.has_focus:
            field.value = ""
            self.query_one("#rows").focus()
        else:
            self.query_one("#nav").focus()

    async def action_quit(self) -> None:
        if not self.busy and len(self.screen_stack) == 1:
            self.action_execute("quit")

    def authenticate(self) -> None:
        with self.suspend():
            result = subprocess.run(["sudo", "-v"], check=False)
        if result.returncode:
            raise ValueError("Authentication cancelled or refused")

    def menu(self) -> dict[str, str]:
        result = {
            "info": "System information",
            "changes": "Changes and validation",
            "logs": "Previous operations",
            "history": "Preference history",
            "filter": "Search filters",
            "preview": "Preview theme or wallpaper",
        }
        if self.s.readonly:
            return result
        operations = OPERATIONS.copy()
        if self.ops.embedded:
            for name in ("switch", "rollback"):
                del operations[name]
        result = (
            operations
            | result
            | {
                "discard": "Discard unsaved changes",
                "recover": "Recover draft",
                "reset": "Reset one setting",
                "section": "Reset section",
                "all": "Reset all",
                "import": "Import preferences",
                "export": "Export portable preferences",
                "wallpaper": "Import local wallpaper",
                "theme": "Import local GRUB directory or archive",
            }
        )
        if self.git.pending.is_file():
            result["retry"] = "Retry pending push"
        elif self.ops.verified:
            result["publish"] = "Review commit and push"
        return result

    async def choose(self, title: str, items: dict[str, str]) -> str | None:
        if not items:
            self.notice("No entries available")
            return None
        return await self.push_screen_wait(Menu(title, items))

    async def review(
        self, title: str, body: str, confirm: str = "", prompt: str | None = None
    ) -> str | None:
        return await self.push_screen_wait(Review(title, body, confirm, prompt))

    async def filters(self) -> None:
        items = {
            "clear": "Clear filters",
            "modified": ("Show all" if self.modified else "Modified only"),
            "advanced": ("Hide" if self.advanced else "Show") + " advanced settings",
        }
        if self.section == "keybindings":
            for spec in self.schema.fields.values():
                if "app" in spec:
                    items["app:" + spec["app"]] = "App   " + spec["app"]
                    if not self.app_filter or spec["app"] == self.app_filter:
                        items["category:" + spec["category"]] = (
                            "Category   " + spec["category"]
                        )
        choice = await self.choose("Filter settings", items)
        if choice == "clear":
            self.modified = self.advanced = False
            self.app_filter = self.category = ""
            self.query_one("#search", Input).value = ""
        elif choice == "advanced":
            self.advanced = not self.advanced
        elif choice == "modified":
            self.modified = not self.modified
        elif choice and choice.startswith("app:"):
            self.app_filter = choice[4:]
            self.category = ""
        elif choice:
            self.category = choice.split(":", 1)[1]

    async def replace(self, title: str, new: Values) -> None:
        updates = changes(self.s.values, new)
        body = summary(self.s.values, updates)
        if self.s.readonly or not updates:
            await self.review(title, body)
        elif await self.review(title, body, "Update draft"):
            self.s.edit(updates)

    def report(self) -> str:
        s = self.s
        pending = (
            summary(s.active, s.values)
            if s.active
            else "Active snapshot unavailable. Draft overrides follow.\n"
            + summary(self.schema.defaults, s.values)
        )
        if s.profile_target:
            pending += f"\n\nNext system profile (boot selection may differ)\n{s.profile_target}\n"
            pending += (
                summary(s.scheduled, s.values)
                if s.scheduled
                else "Profile settings unknown"
            )
        return (
            f"{s.repo}\n\nUnsaved\n{summary(s.saved, s.values)}\n\nCompared with running system\n{pending}\n\nValidation\n"
            + ("\n".join(map(str, self.issues)) or "Valid")
        )

    @work
    async def action_execute(self, action: str) -> None:
        if self.s.readonly and action in OPERATIONS:
            self.notice("Read only")
            return
        if self.busy or len(self.screen_stack) != 1:
            return
        self.busy = True
        try:
            if action == "menu":
                action = await self.choose("Actions", self.menu()) or ""
            if action:
                await self.dispatch(action)
        except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as exc:
            await self.review("Operation stopped", str(exc))
        finally:
            try:
                if self.is_running:
                    self.issues = await asyncio.to_thread(
                        self.schema.issues, self.s.values
                    )
                    self.populate()
            finally:
                self.busy = False

    async def dispatch(self, action: str) -> None:
        key = self.selected()
        s = self.s
        if action == "edit" and key.startswith(":"):
            action = key[1:]
        if action == "quit":
            if s.values == s.saved or await self.review(
                "Leave unsaved changes in a private draft?",
                summary(s.saved, s.values),
                "Keep draft and quit",
            ):
                self.exit()
        elif action == "edit" and key:
            if s.readonly or self.schema.fields[key].get("native"):
                await self.review("Setting details", self.detail())
                return
            value = await self.push_screen_wait(Edit(self.schema, key, s.values[key]))
            if value is not None:
                s.edit({key: value})
                self.notice(
                    "Draft updated    * Unsaved    + Saved, pending    ! Check validation"
                )
        elif action == "filter":
            await self.filters()
        elif action == "info":
            await self.review(
                "System information", await asyncio.to_thread(info, s.repo)
            )
        elif action == "changes":
            s.refresh_active()
            await self.review("Preferences", self.report())
        elif action in ("reset", "section", "all", "discard"):
            if (not key or key.startswith(":")) and action == "reset":
                return
            section = (
                key.split(".", 1)[0] if key in self.schema.fields else self.section
            )
            updates = (
                s.saved
                if action == "discard"
                else s.reset({"reset": key, "section": section, "all": ""}[action])
            )
            await self.replace(self.menu()[action], updates)
        elif action == "history":
            revision = await self.choose(
                "Git history", await asyncio.to_thread(self.git.history)
            )
            if revision:
                await self.replace(
                    "Compare historical preferences",
                    s.imported(self.git.version(revision)),
                )
        elif action in ("recover", "logs"):
            logs = action == "logs"
            paths = sorted(s.state.glob("*.log"), reverse=True) if logs else s.drafts()
            name = await self.choose(
                self.menu()[action], {p.name: p.name for p in paths}
            )
            if name:
                data = resources.regular(
                    s.state / name, 32 * 1024**2 if logs else LIMIT
                )
                if logs:
                    await self.review(name, data.decode(errors="replace")[-80000:])
                else:
                    await self.replace("Recover draft", s.imported(data))
        elif action == "export":
            path = await self.review(
                "Export portable preferences",
                "Local resource IDs are reset. Existing files are never replaced.",
                "Export",
                str(Path.home() / "framework-preferences.json"),
            )
            if path:
                s.export(Path(path).expanduser())
                self.notice("Exported " + path)
        elif action in ("import", "theme", "wallpaper"):
            await self.import_file(action)
        elif action == "preview":
            await self.preview(key)
        elif action in OPERATIONS:
            await self.operation(action)
        elif action == "publish":
            await self.publish()
        elif action == "retry":
            sha = resources.regular(self.git.pending, 128).decode()
            if await self.review(
                "Retry push", f"Publish local commit {sha} to origin/main?", "Push"
            ):
                await asyncio.to_thread(self.git.push, sha)
                self.notice("Pushed to main")

    async def import_file(self, action: str) -> None:
        self.s.writable()
        path = await self.push_screen_wait(
            Picker(self.menu()[action], action == "theme")
        )
        if not path:
            return
        if action == "import":
            await self.replace(
                "Import preferences",
                self.s.imported(resources.regular(path, LIMIT, importing=True)),
            )
        elif await self.review(
            "Copy local asset?",
            f"{path}\n\nUse trusted public assets only. Files enter the Nix store. Keep a backup. Imports are ignored by Git. Check licenses and size before sharing.",
            "Import",
        ):
            name = await asyncio.to_thread(
                resources.install, path, self.schema.local, action
            )
            key = "bootloader.theme" if action == "theme" else "appearance.wallpaper"
            self.s.edit({key: name})
            self.notice("Imported into local storage. Save separately.")

    async def preview(self, key: str) -> None:
        if key not in ("bootloader.theme", "appearance.wallpaper"):
            key = (
                "bootloader.theme"
                if self.section == "bootloader"
                else "appearance.wallpaper"
            )
        value = self.s.values[key]
        if value in self.schema.themes:
            spec = self.schema.themes[value]
            url = spec["preview"]
            body = f"{spec['author']} · {spec['license']} · {spec['version']}\n{spec['source']}\n\n{spec['notes']}"
            if not url:
                await self.review(
                    spec["name"],
                    body
                    + "\n\nNixOS — Current generation\nWindows 11 (if present)\nNixOS — Previous generations",
                )
                return
            if not await self.review(
                spec["name"],
                body + "\n\nOpen the upstream screenshot in Firefox?",
                "Preview",
            ):
                return
        else:
            if value == "mars-express":
                file = Path("/etc/wallpapers/mars-express.jpg")
            else:
                folder = self.schema.local / value
                data = await asyncio.to_thread(
                    resources.verify, folder, value, self.schema.fields[key]["type"]
                )
                images = [n for n in data if n.endswith((".png", ".jpg", ".jpeg"))]
                if not images:
                    await self.review("Local theme", data["theme.txt"].decode())
                    return
                file = folder / max(images, key=lambda n: len(data[n]))
            if not file.is_file():
                raise ValueError("Image is unavailable in this generation")
            url = file.as_uri()
        if not url.startswith(("https://", "file:///")):
            raise ValueError("Invalid preview URL")
        await asyncio.create_subprocess_exec(
            "firefox",
            "--new-tab",
            url,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    async def operation(self, action: str) -> None:
        s = self.s
        s.writable()
        validate = action not in ("rollback", "update")
        if validate:
            s.refresh_active()
            self.issues = await asyncio.to_thread(self.schema.issues, s.values)
            s.current()
        body = WARNINGS[action] + "\n\n"
        if validate:
            if self.issues:
                body += f"Review {len(self.issues)} validation messages before continuing.\n\n"
            body += self.report()
            if any(i.level == "error" for i in self.issues):
                await self.review("Resolve errors first", body)
                return
        elif action == "update":
            body += (s.repo / "nixpkgs-channel").read_text()
        if action in ("switch", "boot", "build"):
            body += f"\n\nTrusted NixOS entry   {self.ops.entry()}\nThe complete configuration at this path will be built."
        if not await self.review(OPERATIONS[action], body, OPERATIONS[action]):
            return
        if action == "save":
            await asyncio.to_thread(s.save)
            self.notice("Preferences saved. No rebuild requested.")
            return
        progress = Progress(self.ops)
        await self.push_screen(progress)
        try:
            result = await asyncio.to_thread(self.ops.run, action)
        finally:
            progress.dismiss()
            s.refresh_active()
        self.notice(result)
        if self.ops.verified and s.original != s.raw:
            if await self.review(
                "Operation complete",
                result + "\nReview a commit for settings/preferences.json?",
                "Review Git diff",
            ):
                await self.publish()
        else:
            await self.review("Operation complete", result)

    async def publish(self) -> None:
        review = await asyncio.to_thread(self.git.review, self.ops.verified or b"")
        message = await self.review(
            "Publish to origin/main",
            review.diff
            + "\n\nOnly settings/preferences.json will be committed. Check that the diff contains no private data.",
            "Commit and push",
            "Update Framework preferences",
        )
        if message:
            sha = await asyncio.to_thread(self.git.commit, review, message)
            try:
                await asyncio.to_thread(self.git.push, sha)
            except (OSError, ValueError) as exc:
                raise ValueError(
                    f"{exc}\nLocal commit {sha} retained. Use Actions → Retry pending push."
                ) from exc
            self.notice("Pushed " + sha[:10] + " to main")
