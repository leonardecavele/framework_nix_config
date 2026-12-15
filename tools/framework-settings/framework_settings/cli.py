import argparse
import os
import sys
from pathlib import Path

from .storage import Session, repository


def parse(argv: list[str] | None = None) -> tuple[Session, str, str, bool]:
    parser = argparse.ArgumentParser(prog="framework-config")
    parser.add_argument("--repo", type=Path, help="Trusted configuration clone")
    parser.add_argument("--section", default="overview")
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
    if args.section != "overview" and args.section not in session.schema.sections:
        parser.error("Choose a section: " + ", ".join(session.schema.sections))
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
            toggle(argv[1:])
        except (OSError, ValueError, RuntimeError) as exc:
            sys.exit(str(exc))
        return
    if argv[:1] == ["--config"] or (
        argv and "--page" not in argv and argv[0] not in ("-h", "--help")
    ):
        from .ui import Settings

        Settings(*parse(argv[1:] if argv[0] == "--config" else argv)).run()
        return
    from .daily import PAGES, Daily

    parser = argparse.ArgumentParser(
        prog="framework-settings",
        epilog="Use framework-config to edit reproducible preferences. Legacy configuration flags still work.",
    )
    parser.add_argument("--page", choices=(*PAGES, "projects"), default="home")
    parser.add_argument("--read-only", action="store_true")
    args = parser.parse_args()
    Daily(args.page, args.read_only).run()
