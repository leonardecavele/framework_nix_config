import argparse
import os
import sys
from pathlib import Path

from .storage import Session, repository


def parse(
    argv: list[str] | None = None, *, graphical=False
) -> tuple[Session, str, str, bool]:
    parser = argparse.ArgumentParser(prog="framework-config")
    parser.add_argument("--repo", type=Path, help="Trusted configuration clone")
    parser.add_argument("--section", default="appearance" if graphical else "overview")
    parser.add_argument(
        "--app", default="", help="Limit keybindings to one application"
    )
    parser.add_argument("--read-only", action="store_true")
    parser.add_argument(
        "--embedded", action="store_true", help="Disable live activation"
    )
    args = parser.parse_args(argv)
    try:
        session = Session(repository(args.repo), args.read_only)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    if (
        args.section not in ("overview", "updates")
        and args.section not in session.schema.sections
        and not (graphical and args.section == "taskbar")
    ):
        parser.error("Choose a section: updates, " + ", ".join(session.schema.sections))
    if args.app and (
        args.section != "keybindings"
        or not session.schema.select(session.values, "keybindings", app=args.app)
    ):
        parser.error("Choose an existing application with --section keybindings")
    return (
        session,
        args.section,
        args.app,
        args.embedded or bool(os.environ.get("NVIM")),
    )


def main() -> None:
    argv = sys.argv[1:]
    if argv in (["--prepare-update"], ["--prepare-update", "--scheduled"]):
        from .updates import background

        try:
            background(scheduled=len(argv) == 2)
        except (OSError, ValueError, RuntimeError) as exc:
            sys.exit(str(exc))
        return
    if argv[:1] == ["--jetbrains"] and len(argv) == 2:
        from . import jetbrains

        status = jetbrains.prepare(jetbrains.installed()[argv[1]])
        if status.startswith(("Skipped", "Deferred", "Interrupted")):
            print(status, file=sys.stderr)
        return
    if argv == ["--battery-check"]:
        from .hardware import check

        check()
        return
    if argv == ["--restore-displays"]:
        from .displays import restore

        restore()
        return
    if argv == ["--scheduled"]:
        from .backup import scheduled

        scheduled()
        return
    if argv[:1] == ["--open"]:
        from .files import open_target

        try:
            open_target(argv[1:])
        except (OSError, ValueError, RuntimeError) as exc:
            sys.exit(str(exc))
        return
    if argv[:1] == ["--window"]:
        from .session import toggle

        try:
            if argv[1:] == ["floating"]:
                toggle(argv[1:])
            else:
                from .desktop import open_window

                open_window(False, ["--page", *argv[1:]], parse)
        except (OSError, ValueError, RuntimeError) as exc:
            sys.exit(str(exc))
        return
    config = argv[:1] == ["--config"]
    if config:
        argv = argv[1:]
    if "--tui" in argv and "--gui" in argv:
        sys.exit("Choose either --gui or --tui")
    display = bool(os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY"))
    gui = "--gui" in argv or (not argv and display and not os.environ.get("NVIM"))
    gui = gui and "--embedded" not in argv
    argv = [arg for arg in argv if arg not in ("--gui", "--tui")]
    config = config or bool(
        argv and "--page" not in argv and argv[0] not in ("-h", "--help")
    )
    if gui:
        if not display:
            sys.exit("No graphical display. Use --tui.")
        from .desktop import open_window

        open_window(config, argv, parse)
        return
    if config:
        from .ui import Settings

        Settings(*parse(argv)).run()
        return
    from .daily import PAGES, Daily

    parser = argparse.ArgumentParser(
        prog="framework-settings",
        epilog="Use framework-config to edit reproducible preferences. Legacy configuration flags still work.",
    )
    parser.add_argument("--page", choices=(*PAGES, "projects"), default="home")
    parser.add_argument("--read-only", action="store_true")
    parser.add_argument("--tui", action="store_true", help="Use terminal controls")
    parser.add_argument("--gui", action="store_true", help="Use GTK on the desktop")
    args = parser.parse_args(argv)
    Daily(args.page, args.read_only).run()
