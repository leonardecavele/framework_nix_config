"""Settings browser and explicit command dispatch."""

import asyncio
import subprocess
from pathlib import Path
from typing import ClassVar

from rich.text import Text
from textual import events, work
from textual.app import App, ComposeResult
from textual.binding import BindingType
from textual.containers import Horizontal, HorizontalScroll
from textual.widgets import Button, Input, OptionList, Static
from textual.widgets.option_list import Option

from . import register, resources
from .deployment import OPERATIONS, WARNINGS, Deployment, summary
from .dialogs import Edit, List, Menu, Picker, Progress, Review
from .model import Values, changes
from .operations import info
from .storage import LIMIT, Session
from .themes_ui import THEME, ThemePicker
from .update_view import matches
from .updates_ui import Updates


class Settings(App[None]):
    TITLE = "Framework Config"
    ENABLE_COMMAND_PALETTE = False
    BINDINGS: ClassVar[list[BindingType]] = [
        ("ctrl+f,slash", "search", "Search"),
        ("f1", "execute('daily')", "Session"),
        ("f2", "execute('apply')", "Save & Apply"),
        ("f3", "execute('menu')", "Actions"),
        ("f4", "execute('filter')", "Filter"),
        ("f6", "execute('preview')", "Preview"),
        ("f8", "execute('build')", "Build"),
        ("escape,h,left", "go_back", "Back"),
        ("space", "toggle_value", "Toggle"),
        ("question_mark", "execute('help')", "Help"),
        ("q", "quit", "Quit"),
    ]
    CSS_PATH = "settings.tcss"

    def __init__(
        self,
        session: Session,
        section: str = "overview",
        app: str = "",
        embedded: bool = False,
    ):
        super().__init__()
        self.deployment = Deployment(
            self, session, embedded, lambda: self.call_from_thread(self.authenticate)
        )
        self.s = self.deployment.s
        self.schema = self.s.schema
        self.git = self.deployment.git
        self.ops = self.deployment.ops
        self.issues = self.deployment.issues
        self.theme = "textual-light"
        self.animation_level = "none"
        self.section = section
        self.app_filter = app
        self.category = ""
        self.modified = False
        self.advanced = False
        self.busy = False
        self.rows: list[str] = []
        self.showing_hint = False
        self.sections = [
            k
            for k in dict.fromkeys([*register.CATEGORIES, *self.schema.sections])
            if k in self.schema.sections
        ]
        self.tabs = ["overview", *self.sections[:6], "updates", "more"]

    def notice(self, message: str) -> None:
        self.showing_hint = False
        self.query_one("#status", Static).update(message)

    def authenticate(self) -> None:
        with self.suspend():
            result = subprocess.run(["sudo", "-v"], check=False)
        if result.returncode:
            raise ValueError("Authentication cancelled or refused")

    async def review(
        self,
        title: str,
        body: str,
        confirm: str = "",
        prompt: str | None = None,
        secondary: str = "",
    ) -> str | None:
        return await self.push_screen_wait(
            Review(title, body, confirm, prompt, secondary)
        )

    async def start_progress(self):
        progress = Progress(self.ops)
        await self.push_screen(progress)

        def done() -> None:
            progress.dismiss()

        return done

    def compose(self) -> ComposeResult:
        yield Static("Framework Config", id="top", markup=False)
        with HorizontalScroll(id="nav", can_focus=False):
            for section in self.tabs:
                yield Button(register.name(section), id="tab-" + section, compact=True)
        with Horizontal(id="heading"):
            yield Static("", id="crumb", markup=False)
            yield Input(placeholder="/   Find any setting", id="search")
        yield Static("", id="legend", classes="legend", markup=False)
        yield List(id="rows", markup=False)
        yield Static("", id="detail", markup=False)
        yield Updates(self.deployment)
        yield Static("", id="status", markup=False)
        with HorizontalScroll(id="bar", can_focus=False):
            if not self.s.readonly:
                yield Button(
                    "Save & Apply F2", id="save", variant="primary", compact=True
                )
            yield Button("Actions F3", id="menu", compact=True)
            yield Button("Back Esc", id="back", compact=True)
            yield Button("Filter F4", id="filter", compact=True)
            yield Button("Preview F6", id="preview", compact=True)
            if not self.s.readonly:
                yield Button("Reset", id="reset", compact=True)
                yield Button("Build F8", id="build", compact=True)
            yield Button("Help ?", id="help", compact=True)
            yield Button("Quit", id="quit", compact=True)

    def get_css_variables(self) -> dict[str, str]:
        from .palette import textual_colors

        return super().get_css_variables() | textual_colors()

    def on_mount(self) -> None:
        self.populate()
        self.focus_rows()
        self.hint()
        if self.s.unverified and not self.has_class("updates"):
            self.notice(
                "Last application unverified. F3 logs   ·   F2 review and retry"
            )
        elif self.s.drafts() and not self.s.readonly:
            self.notice(
                "Recovery draft available. Open Actions → Recover draft to inspect it."
            )

    def on_resize(self, event: events.Resize) -> None:
        self.set_class(event.size.width < 56, "short")
        self.set_class(event.size.width < 76, "tiny")
        self.set_class(event.size.height < 20, "low")
        # Both the navigation and action bars must fit without horizontal scrolling.
        self.set_class(event.size.width < 116 or event.size.height < 30, "compact")
        if self.is_mounted and self.query("#rows"):
            self.query_one("#search", Input).placeholder = (
                "/  Find" if self.has_class("tiny") else "/   Find any setting"
            )
            self.call_after_refresh(self.populate)
            if self.showing_hint:
                self.hint()

    def hint(self) -> None:
        if self.has_class("updates"):
            short = "Enter Open   F5 Refresh   Esc Back"
            full = "Enter  Open    Shift+Tab  Details    F5  Refresh    Esc  Back"
        else:
            short = "j k Move   Enter Open   / Find   Esc Back"
            full = (
                "j k  Move    Enter  Open    /  Find    Esc  Back    ?  Help    q  Quit"
            )
        self.notice(short if self.has_class("tiny") else full)
        self.showing_hint = True

    def focus_rows(self) -> None:
        self.query_one(
            "#update-actions" if self.has_class("updates") else "#rows"
        ).focus()

    def populate(self, prefer: str = "") -> None:
        rows = self.query_one("#rows", List)
        old = prefer or self.selected()
        query = self.query_one("#search", Input).value.strip()
        updates = self.section == "updates" and not query
        self.set_class(updates, "updates")
        overview = self.section == "overview" and not query
        shortcuts = self.section == "keybindings" and not query
        title = "Framework Config"
        status = register.status(self.s)
        if updates and status == "All changes applied":
            status = ""
        width = max(28, self.size.width - (2 if self.has_class("compact") else 8))
        if width > 86:
            title += (
                "     "
                + str((self.s.active or self.s.saved)["general.hostname"])
                + "  /  NixOS"
            )
        self.query_one("#top", Static).update(
            Text(
                title + " " * max(2, width - len(title) - len(status)) + status,
                no_wrap=True,
                overflow="ellipsis",
            )
        )
        tab = self.section if self.section in self.tabs else "more"
        for button in self.query("#nav Button"):
            button.set_class(button.id == "tab-" + tab, "chosen")
        if updates:
            self.rows = []
            self.query_one("#crumb", Static).update("Framework Update")
            self.query_one(Updates).show_status()
            return
        if overview:
            self.rows = ["@" + k for k in self.sections]
            headings = ("Category", "Details", "In use", "Draft")
        else:
            self.rows = self.schema.select(
                self.s.values,
                self.section,
                query,
                self.app_filter,
                self.category,
                self.modified,
                self.advanced,
            )
            headings = (
                ("Action", "Also bound to", "Current", "New key")
                if shortcuts
                else ("Setting", "Description", "In use", "Draft")
            )
        crumbs = [
            "Search"
            if query
            else self.section.title()
            if self.section == "keybindings"
            else register.name(self.section),
            self.app_filter,
            self.category,
            "Modified" if self.modified else "",
            "Advanced" if self.advanced else "",
            str(len(self.rows)) if not overview else "",
        ]
        self.query_one("#crumb", Static).update("   /   ".join(filter(None, crumbs)))
        width -= 4
        self.query_one("#legend", Static).update(register.columns(width, headings))
        options = []
        rows.row_height = (
            2
            if not self.has_class("compact")
            and len(self.rows) <= 10
            and self.section != "system"
            else 1
        )
        for key in self.rows:
            fields = (
                register.overview(self.s, key[1:])
                if overview
                else register.row(self.s, key, self.issues, shortcuts)
            )
            line = register.columns(width, fields)
            if rows.row_height == 2:
                line.append("\n ")
            options.append(Option(line, id=key))
        if (
            query
            and not self.modified
            and not self.category
            and not self.app_filter
            and matches(query)
        ):
            self.rows.append(":updates")
            options.append(Option("System updates…", id=":updates"))
        if self.section == "system" and not query and not self.modified:
            menu = self.menu()
            for action in (
                "updates",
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
                    options.append(Option(menu[action] + "…", id=":" + action))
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
        if key == ":updates":
            body = "Prepare a stable release and review it before choosing the next NixOS boot."
        elif key.startswith(":"):
            body = WARNINGS.get(
                key[1:], "Inspect system information, changes and logs."
            )
        elif key.startswith("@"):
            title, desc, _ = register.CATEGORIES.get(
                key[1:], (register.name(key[1:]), "", "")
            )
            body = f"{title}    /    {desc}\n\nEnter to open. Select a setting to compare its active, saved and draft values."
        elif key:
            spec = self.schema.fields[key]
            value = self.s.values[key]
            context = spec.get("help", spec["title"])
            if spec["type"] == "binding":
                context = (
                    f"{spec['app']} / {spec['category']} / {spec['mode']}    {spec['title']}"
                    + (
                        " · Native, read only"
                        if spec.get("native")
                        else " · Primary shortcut, then alternatives"
                    )
                )
            elif spec["type"] == "theme" and value in self.schema.themes:
                context = self.schema.themes[value]["notes"] + "   ·   Enter to preview"
            elif "min" in spec:
                context += f" ({spec['min']}–{spec['max']})"
            profile = ""
            if self.s.profile_target:
                profile = "    Profile  " + register.value(
                    self.s, self.s.scheduled, key
                )
            details = [
                str(i) for i in self.issues if i.key == key or key + " " in i.message
            ]
            body = (
                f"{key}    Default  {register.value(self.s, self.schema.defaults, key)}\n"
                f"Active  {register.value(self.s, self.s.active, key)}    Saved  {register.value(self.s, self.s.saved, key)}    Draft  {register.value(self.s, self.s.values, key)}{profile}\n"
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
        if event.option_list.id == "rows":
            self.action_execute("edit")
        elif event.option_list.id == "update-actions" and event.option_id:
            self.action_execute("updates:" + event.option_id)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search":
            if event.value:
                self.app_filter = self.category = ""
            self.populate()
            self.hint()

    def on_input_submitted(self) -> None:
        self.focus_rows()

    def open_section(self, section: str) -> None:
        old = self.section
        self.section = section
        self.app_filter = self.category = ""
        self.modified = False
        self.query_one("#search", Input).value = ""
        self.populate("@" + old if section == "overview" else "")
        self.focus_rows()
        self.hint()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button = event.button.id or ""
        if self.busy or event.button not in self.query("#nav Button, #bar Button"):
            return
        if button.startswith("tab-") and button != "tab-more":
            self.open_section(button[4:])
        elif button == "back":
            self.action_go_back()
        else:
            self.action_execute("apply" if button == "save" else button)

    def action_search(self) -> None:
        if len(self.screen_stack) == 1:
            self.app_filter = self.category = ""
            self.query_one("#search", Input).focus()
            self.populate()

    def action_toggle_value(self) -> None:
        if (
            self.query_one("#rows").has_focus
            and self.schema.fields.get(self.selected(), {}).get("type") == "boolean"
        ):
            self.action_execute("toggle")

    def action_go_back(self) -> None:
        field = self.query_one("#search", Input)
        if field.value or field.has_focus:
            field.value = ""
            self.populate()
            self.focus_rows()
            self.hint()
        elif self.section != "overview":
            self.open_section("overview")
        else:
            self.query_one("#rows").focus()

    async def action_quit(self) -> None:
        if not self.busy and len(self.screen_stack) == 1:
            self.action_execute("quit")

    def menu(self) -> dict[str, str]:
        result = {
            "updates": "System updates",
            "help": "Keyboard help",
            "ideavim": "IdeaVim mappings",
            "daily": "Session settings    F1",
            "info": "System information",
            "changes": "Changes and validation",
            "logs": "Previous operations",
            "history": "Preference history",
            "filter": "Search filters",
            "preview": "Preview theme or wallpaper",
        }
        if self.s.readonly:
            return result
        result = (
            self.deployment.operations()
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

    @work
    async def action_execute(self, action: str) -> None:
        if self.has_class("updates") and action in (
            "apply",
            "build",
            "filter",
            "preview",
        ):
            self.notice("Esc  Back to preferences    F3  All actions")
            return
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
        if action == "updates:logs":
            action = "logs"
        if action == "updates":
            self.open_section("updates")
        elif action == "updates:system":
            self.open_section("system")
        elif action in ("daily", "updates:backups"):
            from .controls import page_for
            from .daily import Panel

            section = await self.push_screen_wait(
                Panel(
                    "backups"
                    if action == "updates:backups"
                    else page_for(self.section),
                    self.s.readonly,
                    self.ops.embedded,
                    linked=True,
                )
            )
            if section:
                self.open_section(section)
        elif action.startswith("updates:"):
            await self.query_one(Updates).perform(action.removeprefix("updates:"))
        elif action == "tab-more":
            section = await self.choose(
                "All categories",
                {k: register.name(k) for k in [*self.sections, "updates"]},
            )
            if section:
                self.open_section(section)
        elif action == "ideavim":
            from .ideavim import config

            home = Path.home() / ".ideavimrc"
            managed = home.is_symlink() and home.readlink() == Path(
                "/etc/framework/ideavimrc"
            )
            await self.review(
                "IdeaVim   /   draft mappings",
                ("Managed" if managed else "Personal file or not linked yet")
                + "\n\n"
                + config(s.values),
            )
        elif action == "help":
            if self.has_class("updates"):
                await self.review(
                    "System updates",
                    "j k or arrows    Move    ·    Enter    Choose\nTab or Shift+Tab    Change focus    ·    Esc    Back\nF1    Session maintenance    ·    F3    All actions\nF5    Refresh local status\n\n"
                    "Preparation does not install an update. Review the report and confirm before selecting a release for the next boot. This page refreshes automatically.",
                )
                return
            await self.review(
                "Keyboard    /    " + register.name(self.section),
                "j k or arrows    Move    ·    gg / G    First / last\nCtrl+d / Ctrl+u    Half a page    ·    n / N    Next / previous match\nEnter or l    Open    ·    Space    Toggle a switch\n/    Search all settings or filter themes\nEsc or h    Back    ·    q    Close    ·    Tab / Shift+Tab    Change focus\n\nF1    Session settings    ·    F2    Save & Apply    ·    F3    Actions, Save only, logs and recovery\nF4    Filters and advanced settings    ·    F6    Preview    ·    F8    Build only\n\nIn a text field, type normally. Enter accepts the field. Esc cancels.\nConfirmation starts on Cancel. Use Tab to select an action.\n\n"
                + self.detail(),
            )
        elif action == "edit" and key.startswith("@"):
            self.open_section(key[1:])
        elif action == "quit":
            if s.values == s.saved or await self.review(
                "Leave unsaved changes in a private draft?",
                summary(s.saved, s.values),
                "Keep draft and quit",
            ):
                self.exit()
        elif action in ("edit", "toggle") and key:
            if key == THEME:
                await self.preview(key)
                return
            if "mime" in self.schema.fields[key]:
                from .files import choices

                heading, handlers = await asyncio.to_thread(
                    choices, self.schema.fields[key], s.values[key]
                )
                if s.readonly:
                    await self.review("Default apps", heading)
                else:
                    handler = await self.choose(heading, handlers)
                    if handler:
                        s.edit({key: handler})
                return
            if s.readonly or self.schema.fields[key].get("native"):
                await self.review("Setting details", self.detail())
                return
            value = (
                not s.values[key]
                if action == "toggle"
                else await self.push_screen_wait(
                    Edit(self.schema, key, s.values[key], s.values)
                )
            )
            if value is not None:
                s.edit({key: value})
                self.notice(
                    "Draft updated   ·   F2 review and apply    F3 discard or save only"
                )
        elif action == "filter" and self.section == "overview" and key.startswith("@"):
            self.open_section(key[1:])
            await self.filters()
        elif action == "filter":
            await self.filters()
        elif action == "info":
            await self.review(
                "System information", await asyncio.to_thread(info, s.repo)
            )
        elif action == "changes":
            s.refresh_active()
            await self.review("Preferences", self.deployment.report())
        elif action in ("reset", "section", "all", "discard"):
            if key not in self.schema.fields and action == "reset":
                self.notice("Open a setting to reset it.")
                return
            section = (
                key.split(".", 1)[0]
                if key in self.schema.fields
                else key[1:]
                if key.startswith("@")
                else self.section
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
                if logs:
                    await self.deployment.show_log(s.state / name)
                else:
                    data = resources.regular(s.state / name, LIMIT)
                    await self.replace("Recover draft", s.imported(data))
        elif action == "export":
            await self.deployment.export()
        elif action in ("import", "theme", "wallpaper"):
            await self.import_file(action)
        elif action == "preview":
            await self.preview(key)
        elif action in OPERATIONS:
            await self.deployment.operation(action)
        elif action == "publish":
            await self.deployment.publish()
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
                if self.section == "bootloader" or key == "@bootloader"
                else "appearance.wallpaper"
            )
        if key == THEME:
            slug = await self.push_screen_wait(ThemePicker(self.s, self.ops.embedded))
            if slug and not self.s.readonly:
                self.s.edit({key: slug})
                self.notice("Theme selected    ·    F2 review for next boot")
            return
        value = self.s.values[key]
        if value == "mars-express":
            file = Path("/etc/wallpapers/mars-express.jpg")
        else:
            folder = self.schema.local / value
            data = await asyncio.to_thread(resources.verify, folder, value, "wallpaper")
            file = folder / next(iter(data))
        if not file.is_file():
            raise ValueError("Image is unavailable in this generation")
        url = file.as_uri()
        await asyncio.create_subprocess_exec(
            "firefox",
            "--new-tab",
            url,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
