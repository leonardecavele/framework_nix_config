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
        # A running desktop has its own working directory and environment.
        parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
        parser.add_argument(
            "--repo", default=os.environ.get("FRAMEWORK_SETTINGS_REPO") or None
        )
        options, args = parser.parse_known_args(argv)
        if options.repo is not None:
            args.extend(["--repo", os.path.abspath(os.path.expanduser(options.repo))])
        if os.environ.get("NVIM") and "--embedded" not in args:
            args.append("--embedded")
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
    desktop = None

    def activate(_, payload):
        nonlocal args
        request_args = payload.unpack()
        if desktop is not None:
            desktop.dispatch(request_args)
        elif request_args and request_args[0] != "desktop":
            # Registration exposes the action before GTK finishes starting.
            args = request_args

    show.connect("activate", activate)
    app.add_action(show)
    app.register(None)
    if app.get_is_remote():
        app.activate_action("show", GLib.Variant("as", args))
        app.get_dbus_connection().flush_sync(None)
        return

    from .gtk_desktop import Desktop

    desktop = Desktop(app, parse)
    desktop.dispatch(args)
    desktop.loop.run()
