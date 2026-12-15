import argparse
import os
from pathlib import Path

from .storage import Session, repository


def parse(argv: list[str] | None = None) -> tuple[Session, str, str, bool]:
    parser = argparse.ArgumentParser(prog="framework-settings")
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
    from .ui import Settings

    Settings(*parse()).run()
