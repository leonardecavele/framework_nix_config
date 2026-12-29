"""Launcher. Only an explicit action may run a desktop entry or project tool."""

import getpass

from . import projects, register
from .applications import rank
from .gtk_config import ICONS
from .gtk_menu import popup, power
from .gtk_settings import NAV
from .gtk_tasks import secondary
from .gtk_window import (
    Gdk,
    GLib,
    Gtk,
    Window,
    box,
    button,
    clear,
    icon,
    label,
    logo,
    scroll,
)
from .local import DesktopState
from .project_actions import project_action


class Projects(Window):
    scan_id = 0

    def __init__(self, readonly, bar, mode):
        super().__init__("projects", "Framework", 680, 632)
        self.catalog = bar.catalog
        self.readonly, self.bar = readonly, bar
        self.local = DesktopState("projects")
        self.prefs = bar.desktop.prefs
        self.editors = projects.available(self.prefs)
        self.found = {}
        self.rows = []
        self.index = 0
        self.category = {"menu": "Home", "projects": "Projects"}.get(mode, "All")
        self.search = Gtk.SearchEntry(
            placeholder_text="Search apps, projects and settings", hexpand=True
        )
        self.search.set_search_delay(55)
        self.search.connect("search-changed", lambda _: self.sync_search())
        self.search.connect("activate", lambda _: self.submit())
        self.body = box(vertical=True, gap=3)
        self.frame = scroll(self.body)
        self.tabs = box(gap=5)
        self.actions = box(
            button("Add   F3", lambda: self.command("add")),
            button("Roots", lambda: self.command("roots")),
            button("Forget", lambda: self.command("forget")),
            label("", expand=True),
            button("Editor   F4", lambda: self.command("editor")),
        )
        footer = box(
            icon("UserRound"),
            label(getpass.getuser(), "strong", True),
            button(
                "Config",
                lambda: self.navigate("overview", True),
                "flat",
                "SlidersHorizontal",
            ),
            button("Settings", lambda: self.navigate("settings"), "flat", "Settings"),
            power(self),
            style="foot",
        )
        panel = box(
            self.search,
            self.tabs,
            self.frame,
            self.status,
            self.actions,
            footer,
            vertical=True,
            style="panel",
            gap=12,
        )
        self.root.append(panel)
        self.render()
        # Only enumerate project roots once the launcher can paint.
        self.win.connect("map", lambda _: GLib.idle_add(self.scan))

    def fit(self, width, height):
        w, h = self.win.get_default_size()
        self.win.set_default_size(min(w, width - 28), min(h, height - 28))

    def scan(self):
        if self.closed:
            return
        self.scan_id += 1
        self.local = DesktopState("projects")
        if self.local.error:
            self.found = {}
            self.render(preserve=True)
            return
        gen = self.scan_id
        data = self.local.data

        def show(found):
            if gen == self.scan_id:
                self.found = found
                self.render(preserve=True)

        self.background(lambda: projects.discover(data), show)

    def preferred(self, path):
        return projects.preferred(path, self.found[path], self.local.data, self.prefs)

    def choose_tab(self, name):
        self.category = name
        if name == "Home":
            self.search.set_text("")
        self.render()
        self.search.grab_focus()

    def matches(self, query, category):
        catalog = self.bar.catalog
        entries = []

        def add(kind, title, detail, key, image):
            score = rank(query, title, detail)
            if score is not None:
                entries.append((score, kind, title, detail, key, image))

        if category in ("All", "Projects"):
            for path in self.found:
                add(
                    "Projects",
                    path.name,
                    str(path) + "   ·   " + self.preferred(path),
                    path,
                    "Folder",
                )
        if category in ("All", "Apps"):
            for key in sorted(catalog.apps, key=catalog.title):
                add("Apps", catalog.title(key), "App   ·   " + key, key, "")
        if category in ("All", "Settings"):
            for key, (title, image) in NAV.items():
                add("Settings", title, "Framework Settings", key, image)
            for key, image in ICONS.items():
                add("Config", register.name(key), "Framework Config", key, image)
        return sorted(entries, key=lambda r: r[0])

    def pin_menu(self, b, key):
        if self.readonly:
            return
        pinned = key in self.bar.tasks.pins

        def change(action):
            try:
                self.bar.change(key, action)
                self.render()
                self.search.grab_focus()
            except (OSError, ValueError) as err:
                self.notice(str(err))

        choices = [("Pin to taskbar", "Pin", lambda: change("pin"))]
        if pinned:
            choices = [
                ("Unpin from taskbar", "PinOff", lambda: change("unpin")),
                ("Move left", "ArrowLeft", lambda: change("left")),
                ("Move right", "ArrowRight", lambda: change("right")),
            ]
        popup(self, b, choices)

    def row(self, entry, compact=False):
        _, kind, title, detail, key, image = entry
        b = button(
            title,
            lambda: self.activate(entry),
            "flat" if compact else "nav",
            hint=detail,
        )
        if kind == "Apps":
            img = logo(self.bar.catalog, key, 32 if compact else 25)
            secondary(b, lambda: self.pin_menu(b, key))
        elif kind == "Projects":
            editor = self.bar.catalog.identify(self.preferred(key))
            img = logo(self.bar.catalog, editor, 25) if editor else icon("Folder")
        else:
            img = icon(image)
        if compact:
            name = label(title, "muted", True)
            name.set_xalign(0.5)
            b.set_child(box(img, name, vertical=True, gap=7))
        else:
            b.set_child(
                box(
                    img,
                    box(
                        label(title, "strong", True),
                        label(detail, "muted", True),
                        vertical=True,
                        gap=2,
                    ),
                    icon("ChevronRight"),
                )
            )
        self.rows.append(b)
        return b

    def render(self, *, preserve=False):
        if self.closed:
            return
        query = self.search.get_text().strip()
        # A late project scan can insert rows ahead of the keyboard selection.
        selected = None
        if (
            preserve
            and query == self.rendered
            and self.rows
            and self.rows[self.index].has_css_class("chosen")
        ):
            selected = self.results[self.index]
        self.rendered = query
        category = "All" if query and self.category == "Home" else self.category
        home = category == "Home"
        clear(self.body)
        clear(self.tabs)
        self.index = 0
        self.rows = []
        self.actions.set_visible(category == "Projects")
        self.actions.set_sensitive(not self.readonly and not self.local.error)
        self.tabs.set_visible(not home)
        self.status.set_text("")
        self.frame.get_vadjustment().set_value(0)
        if home:
            self.body.append(
                box(
                    label("Pinned", "strong", True),
                    button(
                        "All apps", lambda: self.choose_tab("Apps"), "flat", "Grid2x2"
                    ),
                )
            )
            self.results = [
                (0, "Apps", self.bar.catalog.title(k), k, k, "")
                for k in self.bar.tasks.pins
            ]
            for offset in range(0, len(self.results), 6):
                group = box(gap=2)
                group.set_homogeneous(True)
                self.body.append(group)
                for entry in self.results[offset : offset + 6]:
                    group.append(self.row(entry, True))
            if not self.results:
                self.body.append(
                    label("Right-click an app in All apps to pin it.", "muted")
                )
            self.body.append(Gtk.Separator())
            self.body.append(
                box(
                    label("Recent projects", "strong", True),
                    button(
                        "All projects",
                        lambda: self.choose_tab("Projects"),
                        "flat",
                        "Folders",
                    ),
                )
            )
            recent = self.matches("", "Projects")[:4]
            for entry in recent:
                self.body.append(self.row(entry))
            self.results += recent
            if not recent:
                self.body.append(
                    label(
                        self.local.error or "Add a project with F3.", "muted", wrap=True
                    )
                )
        else:
            self.tabs.append(
                button(
                    "",
                    lambda: self.choose_tab("Home"),
                    "flat",
                    "ArrowLeft",
                    "Back to menu",
                )
            )
            for name in ("All", "Apps", "Projects", "Settings"):
                self.tabs.append(
                    button(
                        name,
                        lambda n=name: self.choose_tab(n),
                        "current" if category == name else "flat",
                    )
                )
            self.results = self.matches(query, category)
            for entry in self.results:
                self.body.append(self.row(entry))
            if self.local.error and category in ("Projects", "All"):
                self.status.set_text(self.local.error)
            elif not self.results:
                self.status.set_text(
                    "No results. Try a shorter search or add a project with F3."
                )
        if selected and selected in self.results:
            self.select(self.results.index(selected))
        elif self.results and not home:
            self.select(0)

    def select(self, index):
        self.rows[self.index].remove_css_class("chosen")
        self.index = index
        row = self.rows[index]
        row.add_css_class("chosen")
        # Pins are nested in rows. Let the viewport translate their coordinates
        # and wait for layout when a late project scan has rebuilt the list.
        self.frame.get_child().scroll_to(row, None)

    def sync_search(self):
        if self.search.get_text().strip() != self.rendered:
            self.render()

    def submit(self):
        self.sync_search()
        self.activate()

    def activate(self, entry=None):
        if self.busy or not self.results:
            return
        _, kind, _, _, key, _ = entry or self.results[self.index]
        if kind == "Apps":
            if self.readonly:
                return self.notice("Read only")
            try:
                self.bar.open(key)
            except (OSError, RuntimeError, ValueError, GLib.Error) as err:
                self.notice(str(err))
        elif kind == "Projects":
            self.command("open", key)
        else:
            self.navigate(key, kind == "Config")

    def command(self, key, root=None):
        if self.busy or self.readonly:
            return
        if self.local.error:
            return self.notice(self.local.error)
        if root is None and key in ("editor", "forget"):
            self.sync_search()
            if not self.results or self.results[self.index][1] != "Projects":
                self.choose_tab("Projects")
                return
            root = self.results[self.index][4]

        def done(opened):
            if opened:
                self.finish()
            else:
                self.scan()
                self.search.grab_focus()

        self.task(lambda: project_action(self, key, root), done)

    def key(self, _, key, code, state):
        if not self.busy and not self.popup:
            if key in (Gdk.KEY_F3, Gdk.KEY_F4):
                self.command("add" if key == Gdk.KEY_F3 else "editor")
                return True
            if isinstance(self.win.get_focus(), Gtk.Text) and key in (
                Gdk.KEY_Down,
                Gdk.KEY_Up,
                Gdk.KEY_Menu,
                Gdk.KEY_F10,
            ):
                self.sync_search()
                if not self.rows:
                    return False
                if key in (Gdk.KEY_Down, Gdk.KEY_Up):
                    self.select(
                        (self.index + (1 if key == Gdk.KEY_Down else -1))
                        % len(self.rows)
                    )
                    return True
                if (
                    key == Gdk.KEY_Menu
                    or (key == Gdk.KEY_F10 and state & Gdk.ModifierType.SHIFT_MASK)
                ) and self.results[self.index][1] == "Apps":
                    self.pin_menu(self.rows[self.index], self.results[self.index][4])
                    return True
        return super().key(_, key, code, state)
