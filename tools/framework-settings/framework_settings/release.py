"""Constrain updates to newer immutable publications of the installed series."""

import re
from pathlib import Path

from .resources import regular
from .session import run

PIN_FILE = "nixpkgs-channel"
VERSION = re.compile(r"(\d\d\.\d\d)\.(\d{1,12})\.([0-9a-f]{12,40})")
ARCHIVE = "/nixexprs.tar.xz"


def url(version: str) -> str:
    if not VERSION.fullmatch(version):
        raise ValueError("Invalid NixOS release. Check the repository pin.")
    return f"https://releases.nixos.org/nixos/{version[:5]}/nixos-{version}"


def version_of(pin: str) -> str:
    version = pin.rsplit("/nixos-", 1)[-1]
    if url(version) != pin:
        raise ValueError("Unexpected Nixpkgs release URL")
    return version


def pinned(repo: Path) -> str:
    return version_of(regular(repo / PIN_FILE, 512).decode().removesuffix("\n"))


def installed(system: Path) -> str:
    expected, actual = (system / "etc/framework/release").read_text().splitlines()
    if expected != actual:
        raise ValueError(
            "Nixpkgs differs from its pin. Check NIX_PATH and the root channel."
        )
    url(actual)
    return actual


def compare(current: str, candidate: str) -> bool:
    url(current)
    url(candidate)
    if current == candidate:
        return False
    if current[:5] != candidate[:5] or int(candidate.split(".")[2]) <= int(
        current.split(".")[2]
    ):
        raise ValueError(
            "The release is older, ambiguous or from another series. Check the stable channel."
        )
    return True


def latest(current: str) -> str:
    url(current)
    # Inspect the official redirect without following it or downloading the archive.
    try:
        location = run(
            "curl",
            "-q",
            "--proto",
            "=https",
            "-fsSI",
            "--max-time",
            "15",
            "-o",
            "/dev/null",
            "-w",
            "%{redirect_url}",
            f"https://channels.nixos.org/nixos-{current[:5]}{ARCHIVE}",
            timeout=20,
        )
    except RuntimeError as exc:
        raise ValueError(
            "Stable channel unavailable. Check your connection and series support, then retry."
        ) from exc
    if not location.endswith(ARCHIVE):
        raise ValueError("Unexpected stable channel response. No update selected.")
    candidate = version_of(location.removesuffix(ARCHIVE))
    compare(current, candidate)
    return candidate
