"""Desktop dispatch. CLI, Nix rendering and text sessions never initialize GTK."""

import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

from . import session
from .controls import PAGES


def workarea():
    try:
        spaces = json.loads(session.run("swaymsg", "-rt", "get_workspaces", timeout=2))
        return next(v["rect"] for v in spaces if v["focused"])
    except (RuntimeError, ValueError, StopIteration):
        return {"width": 1024, "height": 700, "x": 0, "y": 0}


def open_window(config: bool, argv: list[str], parse):
    from .gtk_window import Gdk, GLib, Gtk
    from .local import active
    from .palette import current, tokens
    from .render import expand

    if os.geteuid() == 0:
        sys.exit("Run the desktop as a normal user")
    role = "config" if config else "settings"
    args = argparse.Namespace()
    if not config:
        parser = argparse.ArgumentParser()
        parser.add_argument(
            "--page",
            default="home",
            choices=(
                *PAGES,
                "projects",
                "sound",
                "network",
                "bluetooth",
                "display",
                "power",
                "usb",
            ),
        )
        parser.add_argument("--read-only", action="store_true")
        args = parser.parse_args(argv)
        if args.page in ("quick", "projects"):
            role = args.page
    name = "framework-" + role
    # Only default invocations coalesce. Never route a read-only request to a writable draft.
    if not argv and os.getenv("SWAYSOCK") and os.getenv("XDG_RUNTIME_DIR"):
        lock = (Path(os.environ["XDG_RUNTIME_DIR"]) / (name + ".desktop")).open("a")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            session.query("swaymsg", "-q", f'[app_id="^{name}$"] focus')
            return
    GLib.set_prgname(name)
    Gtk.init()
    display = Gdk.Display.get_default()
    if not display:
        sys.exit("Display unavailable. Use --tui.")
    style = Gtk.CssProvider()
    css = Path(__file__).with_name("desktop.css").read_text()
    style.load_from_string(expand(css, None, tokens(current(), active())))
    Gtk.StyleContext.add_provider_for_display(
        display, style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
    area = workarea()
    w, h = area["width"], area["height"]
    if config:
        from .gtk_config import Config

        try:
            model, section, app, embedded = parse(argv)
            window = Config(model, section, app, embedded, w, h)
        except SystemExit as exc:
            if not exc.code:
                return
            from .gtk_window import Window

            window = Window("config", "Configuration unavailable", 480, 250)
            window.task(
                lambda: window.review(
                    "Configuration unavailable",
                    "Check the trusted checkout in /etc/framework/repository or specify --repo /path/to/clone.",
                ),
                lambda _: window.finish(),
            )
    elif role == "projects":
        from .gtk_projects import Projects

        window = Projects(args.read_only, w, h)
    else:
        from .gtk_settings import Settings

        window = Settings(args.page, args.read_only, area)
    window.show()
