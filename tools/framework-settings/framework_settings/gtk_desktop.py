"""One visible panel, with distinct configuration drafts for each checkout and mode."""

import json
import os
import subprocess
import threading
from pathlib import Path
from typing import Any

from . import session, workspace
from .gtk_window import Gdk, GLib, Gtk, Window, later
from .local import active
from .palette import current, tokens
from .render import expand

TRANSIENT = {
    "menu",
    "projects",
    "search",
    "quick",
    "context",
    "more",
    "calendar",
    "choose",
}


class Desktop:
    visible: Any = None
    bar: Any = None
    placement: Any = None
    output = ""
    mode = ""
    pending = 0
    prepared: Any = None

    def __init__(self, app, parse):
        self.parse = parse
        self.loop = GLib.MainLoop()
        self.prefs = active()
        self.configs = {}
        Gtk.init()
        display = Gdk.Display.get_default()
        if not display:
            raise SystemExit("Display unavailable. Use --tui.")
        self.style = Gtk.CssProvider()
        self.css = Path(__file__).with_name("desktop.css").read_text()
        self.running_colors = current()
        self.last_colors = None
        self.paint()
        Gtk.StyleContext.add_provider_for_display(
            display, self.style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self.animate = self.prefs.get(
            "appearance.motion", True
        ) and Gtk.Settings.get_default().get_property("gtk-enable-animations")
        if not self.animate:
            Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
        from .gtk_tasks import Taskbar

        self.bar = Taskbar(self, app)
        if os.getenv("SWAYSOCK"):
            GLib.idle_add(self.warm_launcher)
            threading.Thread(target=self.listen, daemon=True).start()

    def warm_launcher(self):
        # Prepare the first menu once. No surface, project scan or worker before map.
        if self.pending or self.visible:
            return False
        from .gtk_projects import Projects

        try:
            self.prepared = Projects(False, self.bar, "menu")
        except (OSError, ValueError, RuntimeError):
            # Report errors through the usual UI if the user requests this view.
            return False
        return False

    def error(self, error):
        session.detached("notify-send", "Framework", str(error))

    def paint(self, colors=None):
        selected = colors or self.running_colors
        if selected != self.last_colors:
            self.style.load_from_string(
                expand(self.css, None, tokens(selected, self.prefs))
            )
            self.last_colors = selected

    def listen(self):
        # One subscription, no idle polling. The compositor closes it at logout.
        with subprocess.Popen(
            [
                "swaymsg",
                "-mrt",
                "subscribe",
                '["window","workspace","output","shutdown"]',
            ],
            stdout=subprocess.PIPE,
            text=True,
            errors="replace",
        ) as stream:
            assert stream.stdout
            for line in stream.stdout:
                event = json.loads(line)
                if event.get("change") == "exit":
                    break
                node = event.get("container", {})
                if (
                    event.get("change") == "new"
                    and node.get("app_id") == "firefox"
                    and self.prefs["desktop.placeBrowser"]
                ):
                    session.detached(
                        "sh",
                        "/etc/framework/sway/place-browser.sh",
                        str(int(node["id"])),
                    )
                if not node and event.get("change") == "unspecified":
                    try:
                        workspace.fit_windows()
                    except RuntimeError:
                        pass
                later(self.changed, event)
        later(self.loop.quit)

    def changed(self, event):
        node = event.get("container", {})
        if (
            self.placement
            and event.get("change") == "new"
            and node.get("pid") == os.getpid()
        ):
            # Sway announces a zero-sized container before committing its layout.
            self.anchor(self.visible, node["id"], 0)
        if self.bar:
            self.bar.changed(event)
        if "current" in event and event.get("change") == "focus" and self.visible:
            self.visible.dismiss_child()
            if self.mode in TRANSIENT and not self.visible.busy and not self.placement:
                self.visible.finish()

    def anchor(self, view, identifier, attempt):
        if view is not self.visible or not self.placement:
            return False
        area, role, center = self.placement
        try:
            panel = next(
                (
                    w
                    for w in workspace.snapshot()
                    if (identifier is None or w.id == identifier)
                    and w.identity == workspace.PANEL
                    and w.pid == os.getpid()
                    and w.active
                    and w.output == self.output
                ),
                None,
            )
            if panel and panel.rect["width"] > 0:
                workspace.anchor(panel, area, role, center)
                self.placement = None
            elif attempt < 3:
                GLib.timeout_add(16, self.anchor, view, identifier, attempt + 1)
                return False
        except RuntimeError as error:
            view.notice(str(error))
        if view is self.visible:
            self.placement = None
            if view.animation and not view.animation.slide.target and not view.hiding:
                view.reveal()
        return False

    def blur(self, view):
        if self.visible is view and not view.win.is_active() and not view.busy:
            view.dismiss_child()
            if self.mode in TRANSIENT:
                view.dismiss()
        return False

    def finished(self, view):
        if self.visible is view:
            self.visible = None
            self.placement = None
            self.mode = ""
            self.paint()
            if self.bar:
                self.bar.publish()
        self.configs = {k: v for k, v in self.configs.items() if v is not view}
        if not os.getenv("SWAYSOCK") and not self.configs and not self.visible:
            self.loop.quit()

    def hide(self):
        view = self.visible
        if not view:
            return
        view.dismiss_child()
        if view.role == "config":
            view.win.set_visible(False)
            self.visible = None
            self.mode = ""
            self.paint()
        else:
            view.finish()

    def visit(self, page, config=False, readonly=False):
        args = ["config", "--section", page] if config else [page]
        if config and not page:
            args = ["config"]
        if readonly:
            args.append("--read-only")
        self.dispatch(args)

    def dispatch(self, args, output="", center=0):
        if not args or args[0] == "desktop":
            return
        self.bar.hover.clear()
        if self.pending:
            GLib.source_remove(self.pending)
        self.pending = GLib.timeout_add(10, self.present, args, output, center)

    def present(self, args, output, center):
        self.pending = 0
        if self.visible and (self.visible.busy or self.visible.modal):
            self.visible.notice("Finish the current operation before switching panels.")
            (self.visible.modal or self.visible.win).present()
            return
        name, *options = args
        if (
            name in TRANSIENT
            and self.mode == name
            and (not output or output == self.output)
            and name not in ("context", "choose")
        ):
            if self.visible.hiding:
                self.visible.reveal()
                self.visible.show()
            else:
                self.visible.dismiss()
            return
        self.hide()
        Gdk.Display.get_default().flush()
        try:
            self.output, area = workspace.workarea(output)
        except (RuntimeError, ValueError, StopIteration):
            self.output, area = "", {"width": 1024, "height": 700, "x": 0, "y": 0}
        try:
            view = self.build(name, options, area)
        except (OSError, ValueError, RuntimeError, SystemExit) as exc:
            view = Window("error", "Unavailable", 480, 250)
            text = (
                str(exc)
                if not isinstance(exc, SystemExit)
                else "Check your configuration clone or use --repo."
            )
            later(
                lambda: view.task(
                    lambda: view.review("Unavailable", text), lambda _: view.finish()
                )
            )
        self.mode = name
        self.visible = view
        view.owner = self
        if name in TRANSIENT and os.getenv("SWAYSOCK"):
            self.placement = (area, name, center)
            if name in ("menu", "projects", "search") and self.animate:
                from .gtk_motion import LauncherFrame

                view.win.set_child(None)
                view.animation = LauncherFrame(view.root, view.finish)
                view.win.set_child(view.animation)
        view.show()
        if self.placement:
            # Slow clients can map before we process Sway's new-window event.
            GLib.timeout_add(750, self.anchor, view, None, 0)
        if self.bar:
            self.bar.publish()

    def build(self, name, options, area):
        w, h = area["width"], area["height"]
        prepared, self.prepared = self.prepared, None
        if prepared and (
            name != "menu" or options or prepared.catalog is not self.bar.catalog
        ):
            prepared.finish()
            prepared = None
        if name == "config":
            from .gtk_config import Config

            key, section, app, embedded = self.parse(options, graphical=True)
            context = (key.repo, key.readonly, embedded)
            config = self.configs.get(context)
            explicit = any(
                option.partition("=")[0] == "--section" for option in options
            )
            if config is None or config.needs_reload(key):
                previous = config
                if previous and not explicit:
                    section, app = previous.page, previous.app_filter
                config = Config(key, section, app, embedded, w, h, self)
                self.configs[context] = config
                if previous:
                    previous.finish()
            elif explicit:
                config.app_filter = app
                config.go(section)
            width, height = config.win.get_default_size()
            config.win.set_default_size(min(width, w - 32), min(height, h - 30))
            return config
        readonly = "--read-only" in options
        if name in ("menu", "search", "projects"):
            from .gtk_projects import Projects

            if self.bar.tasks.recover():
                self.bar.publish()
                if prepared:
                    prepared.render()
            view = prepared or Projects(readonly, self.bar, name)
            view.fit(w, h)
            return view
        if name == "calendar":
            from .gtk_clock import Calendar

            return Calendar()
        if name == "choose":
            from .gtk_previews import Preview

            return Preview(self.bar, options[0], w)
        if name in ("context", "more"):
            from .gtk_tasks import Context

            return Context(self.bar, options[0] if options else "", h)
        from .gtk_settings import Settings

        return Settings("home" if name == "settings" else name, readonly, area)
