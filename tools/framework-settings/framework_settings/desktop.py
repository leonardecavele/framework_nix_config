"""A single GApplication dispatches GUI requests. Console invocations never load GTK."""

import argparse
import os
import sys

from .controls import PAGES

BUS = "org.framework.Desktop"
PAGES_GUI = (
    *PAGES,
    "desktop",
    "menu",
    "more",
    "calendar",
    "settings",
    "projects",
    "search",
    "sound",
    "network",
    "bluetooth",
    "display",
    "power",
    "usb",
)


def request(config, argv):
    if config:
        args = list(argv)
        if "--repo" in args:
            i = args.index("--repo") + 1
            if i < len(args):
                args[i] = os.path.abspath(args[i])
        return ["config", *args]
    parser = argparse.ArgumentParser()
    parser.add_argument("--page", default="home", choices=PAGES_GUI)
    parser.add_argument("--read-only", action="store_true")
    parsed = parser.parse_args(argv)
    return [parsed.page, *(["--read-only"] if parsed.read_only else [])]


def open_window(config: bool, argv: list[str], parse):
    if os.geteuid() == 0:
        sys.exit("Run the desktop as a normal user")
    args = request(config, argv)
    # Layer-shell must load before GTK/Wayland, only in this process.
    if library := os.environ.get("FRAMEWORK_LAYER_SHELL"):
        import ctypes

        ctypes.CDLL(library, mode=ctypes.RTLD_GLOBAL)
    from .gtk_window import Gio, GLib

    GLib.set_prgname("framework-panel")
    app = Gio.Application(application_id=BUS)
    show = Gio.SimpleAction.new("show", GLib.VariantType.new("as"))
    app.add_action(show)
    app.register(None)
    if app.get_is_remote():
        app.activate_action("show", GLib.Variant("as", args))
        app.get_dbus_connection().flush_sync(None)
        return

    from .gtk_desktop import Desktop

    desktop = Desktop(app, parse)
    show.connect("activate", lambda _, payload: desktop.dispatch(payload.unpack()))
    desktop.dispatch(args)
    desktop.loop.run()
