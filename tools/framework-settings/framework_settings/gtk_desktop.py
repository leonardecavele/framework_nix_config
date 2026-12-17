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

TRANSIENT = {"menu", "projects", "search", "quick", "context", "more"}


class Desktop:
    visible: Any = None
    bar: Any = None
    placement: Any = None
    output = ""
    mode = ""
    pending = 0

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
        Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
        from .gtk_tasks import Taskbar

        self.bar = Taskbar(self, app)
        if os.getenv("SWAYSOCK"):
            threading.Thread(target=self.listen, daemon=True).start()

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
            GLib.timeout_add(35, self.anchor, self.visible, node["id"])
        if self.bar:
            self.bar.changed(event)
        if "current" in event and event.get("change") == "focus" and self.visible:
            self.visible.dismiss_child()
            if self.mode in TRANSIENT and not self.visible.busy and not self.placement:
                self.visible.finish()

    def anchor(self, view, identifier):
        if view is not self.visible or not self.placement:
            return False
        area, role, center = self.placement
        try:
            panel = next(
                (
                    w
                    for w in workspace.snapshot()
                    if w.id == identifier and w.output == self.output
                ),
                None,
            )
            if panel and panel.active and panel.rect["width"] > 0:
                workspace.anchor(panel, area, role, center)
                self.placement = None
        except RuntimeError as error:
            view.notice(str(error))
        return False

    def blur(self, view):
        if self.visible is view and not view.win.is_active() and not view.busy:
            view.dismiss_child()
            if self.mode in TRANSIENT:
                view.finish()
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
            view.win.hide()
            self.visible = None
            self.mode = ""
            self.paint()
        else:
            view.finish()

    def visit(self, page, config=False, readonly=False):
        args = ["config", "--section", page] if config else [page]
        if config and page == "overview":
            args = ["config"]
        if readonly:
            args.append("--read-only")
        self.dispatch(args)

    def dispatch(self, args, output="", center=0):
        if not args or args[0] == "desktop":
            return
        if self.pending:
            GLib.source_remove(self.pending)
        self.pending = GLib.timeout_add(25, self.present, args, output, center)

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
            and name != "context"
        ):
            self.hide()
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
        if name in TRANSIENT:
            self.placement = (area, name, center)
        view.show()
        if self.bar:
            self.bar.publish()

    def build(self, name, options, area):
        w, h = area["width"], area["height"]
        if name == "config":
            from .gtk_config import Config

            key, section, app, embedded = self.parse(options, graphical=True)
            context = (key.repo, key.readonly, embedded)
            config = self.configs.get(context)
            if config is None:
                config = Config(key, section, app, embedded, w, h, self)
                self.configs[context] = config
            elif "--section" in options:
                config.app_filter = app
                config.go(section)
            width, height = config.win.get_default_size()
            config.win.set_default_size(min(width, w - 32), min(height, h - 30))
            return config
        readonly = "--read-only" in options
        if name in ("menu", "search", "projects"):
            from .gtk_projects import Projects

            return Projects(readonly, w, h, self.bar, name)
        if name in ("context", "more"):
            from .gtk_tasks import Context

            return Context(self.bar, options[0] if options else "", h)
        from .gtk_settings import Settings

        return Settings("home" if name == "settings" else name, readonly, area)
