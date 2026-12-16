"""Project search never sources an environment until the user launches a project."""

from . import projects
from .gtk_window import Gdk, Gtk, Window, box, button, clear, icon, label, scroll
from .local import Local, active
from .project_actions import project_action


class Projects(Window):
    def __init__(self, readonly, w, h):
        super().__init__(
            "projects", "Open a project", min(820, w - 52), min(572, h - 48)
        )
        self.readonly = readonly
        self.local = Local("projects")
        self.prefs = active()
        self.editors = projects.available(self.prefs)
        self.found = {}
        self.rows = []
        self.results = []
        self.index = 0
        self.search = Gtk.SearchEntry(placeholder_text="Open a project…", hexpand=True)
        self.search.connect("search-changed", lambda _: self.render())
        self.search.connect("activate", lambda _: self.command("open"))
        self.body = box(vertical=True, gap=5)
        self.frame = scroll(self.body)
        self.status.set_text("Searching…")
        self.root.append(
            box(
                box(self.search, button("", self.close, "flat", "X", "Close")),
                self.status,
                self.frame,
                box(
                    button("Add   F3", lambda: self.command("add")),
                    button("Roots", lambda: self.command("roots")),
                    button("Forget", lambda: self.command("forget")),
                    label("", expand=True),
                    button("Editor   F4", lambda: self.command("editor")),
                    button("Open", lambda: self.command("open"), "primary"),
                ),
                vertical=True,
                style="panel",
                gap=14,
            )
        )
        self.scan()

    def scan(self):
        def show(found):
            self.found = found
            self.render()

        self.background(lambda: projects.discover(self.local.data), show)

    def preferred(self, path):
        return projects.preferred(path, self.found[path], self.local.data, self.prefs)

    def render(self):
        clear(self.body)
        text = self.search.get_text().casefold()
        self.results = [p for p in self.found if text in str(p).casefold()]
        self.index = 0
        self.status.set_text(
            "Recent & discovered projects"
            if self.results
            else "No matches. Add a directory with F3."
        )
        self.rows = []
        for i, path in enumerate(self.results):
            name = self.preferred(path)
            if name not in self.editors:
                name = "Choose editor"
            b = button(path.name, lambda j=i: self.command("open", j), "choice")
            b.set_child(
                box(
                    icon("Folder"),
                    box(
                        label(path.name, "strong", True),
                        label(str(path), "muted", True),
                        vertical=True,
                        gap=3,
                    ),
                    label(", ".join(sorted(self.found[path])) or "Other", "muted"),
                    label(name, "strong"),
                )
            )
            b.connect(
                "notify::has-focus",
                lambda btn, _, j=i: self.select(j) if btn.has_focus() else None,
            )
            self.rows.append(b)
            self.body.append(b)
        if self.rows:
            self.select(0)

    def select(self, index):
        self.rows[self.index].remove_css_class("chosen")
        self.index = index
        self.rows[index].add_css_class("chosen")

    def command(self, key, index=None):
        if self.busy or self.readonly:
            return
        root = (
            self.results[self.index if index is None else index]
            if self.results
            else None
        )

        def done(opened):
            if opened:
                self.finish()
            else:
                self.local = Local("projects")
                self.scan()
                self.search.grab_focus()

        self.task(lambda: project_action(self, key, root), done)

    def key(self, _, key, code, state):
        if not self.busy:
            if key in (Gdk.KEY_F3, Gdk.KEY_F4):
                self.command("add" if key == Gdk.KEY_F3 else "editor")
                return True
            if (
                key == Gdk.KEY_Down
                and self.rows
                and isinstance(self.win.get_focus(), Gtk.Text)
            ):
                self.rows[0].grab_focus()
                return True
        return super().key(_, key, code, state)
