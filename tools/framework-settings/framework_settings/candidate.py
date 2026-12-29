"""Unprivileged candidate evaluation and checks against the resulting store tree."""

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import release
from .model import decode
from .operations import Operations
from .resources import regular
from .vcs import Git

# A floor, not a prediction of the download or the space needed by a build.
STORE_RESERVE = 4 * 2**30
BOOT_RESERVE = 64 * 2**20


def space(system: Path, build: bool = False) -> None:
    if build and shutil.disk_usage("/nix").free < STORE_RESERVE:
        raise ValueError(
            "Less than 4 GiB free on /nix. Review storage before building."
        )
    esp = Path((system / "etc/framework/esp").read_text().strip())
    if not esp.is_absolute() or not esp.is_mount():
        raise ValueError(
            "The EFI system partition is not mounted. Check the boot mount before updating."
        )
    for path in {esp, Path("/boot")}:
        if shutil.disk_usage(path).free < BOOT_RESERVE:
            raise ValueError(
                f"Less than 64 MiB free on {path}. Check the boot partition."
            )


def changes(active: Path, result: Path) -> str:
    def versions(path: Path):
        return decode((path / "etc/framework/components.json").read_bytes())

    before, after = versions(active), versions(result)
    lines = [
        f"{name}    {before[name]} → {after[name]}"
        for name in sorted(before.keys() & after.keys())
        if before[name] != after[name]
    ]
    return (
        "\n".join(lines)
        or "No version change in tracked components. Other packages may have changed."
    )


def inputs(ops: Operations) -> str:
    """Keep local source and preference changes out of unattended upgrades."""
    s = ops.session
    s.trusted()
    s.current()
    s.check_targets()
    if not s.running_target or s.profile_target or s.unverified:
        raise ValueError(
            "Check the running and next systems first. Finish pending deployments before updating."
        )
    if not s.active or s.active != s.saved or s.saved != s.values:
        raise ValueError(
            "Resolve preference changes first. Apply or discard your draft before updating."
        )
    directory = s.running_target / "etc/framework"
    if (directory / "repository").read_text().strip() != str(s.repo):
        raise ValueError("Open the clone used by the running system.")
    version = release.installed(s.running_target)
    pin = regular(s.repo / release.PIN_FILE, 512)
    if pin != (release.url(version) + "\n").encode():
        raise ValueError(
            "The repository pin differs from the running system. Review the pin and pending boot."
        )
    expected = decode((directory / "update-inputs.json").read_bytes())
    if not expected:
        raise ValueError("Missing update input hashes. Review the running system.")
    for name, digest in expected.items():
        path = s.repo / name
        # The installation guide links this file to /etc/nixos.
        if name == "hardware-configuration.nix":
            path = path.resolve(strict=True)
        if hashlib.sha256(regular(path)).hexdigest() == digest:
            continue
        raise ValueError(
            f"Configuration or hardware changed ({name}). Review and deploy those changes separately."
        )
    git = Git(s)
    head = git.main()
    if git.text(
        "status",
        "--porcelain",
        "--untracked-files=normal",
        "--",
        "configuration.nix",
        "config",
        "modules",
        "tools",
        "migrations",
        "settings",
        ":(exclude)settings/preferences.json",
    ) or git.text("diff", "--cached", "--name-only", "--", release.PIN_FILE):
        raise ValueError(
            "Local configuration edits or a staged pin need review. The checkout has been left intact."
        )
    # Keep the system's machine-specific wrapper, even when it lives outside Git.
    return hashlib.sha256(
        head.encode()
        + pin
        + s.raw
        + ops.entry().read_bytes()
        + os.fsencode(s.running_target)
    ).hexdigest()


def build(ops: Operations, version: str, link: Path, cwd: Path) -> Path:
    channel = release.url(version)
    # Force just the candidate's defaultChannel. The checkout, root subscription
    # and normal /etc/nixos entry (including local overrides) stay untouched.
    module = (
        '({ lib, ... }: { imports = [ <nixos-config> ]; system.defaultChannel = lib.mkForce "'
        + channel
        + '"; })'
    )
    command = [
        "nix-build",
        "<nixpkgs/nixos>",
        "-A",
        "system",
        "-I",
        "nixpkgs=" + channel + release.ARCHIVE,
        "-I",
        f"nixos-config={ops.entry()}",
        "--arg",
        "configuration",
        module,
        "--out-link",
        str(link),
    ]
    assert ops.log
    ops.note("Building NixOS " + version)
    with ops.log.open("ab") as log:
        proc = subprocess.run(
            command,
            check=False,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=log,
            timeout=6800,
        )
    if proc.returncode:
        raise ValueError(
            f"Nix build failed. Check free space, connectivity and {ops.log.name}."
        )
    # Use the fresh evaluator's output, never a path taken from a previous receipt.
    result = ops.verify(Path(os.fsdecode(proc.stdout.strip())))
    if link.resolve(strict=True) != result or release.installed(result) != version:
        raise ValueError(
            "Unexpected build target or release. Check the NixOS entry point."
        )
    manifest = "etc/framework/update-inputs.json"
    active = ops.session.running_target
    if (
        not active
        or (result / manifest).read_bytes() != (active / manifest).read_bytes()
    ):
        raise ValueError(
            "The build includes changed source files. Deploy those separately."
        )
    return result


def check(ops: Operations, result: Path) -> None:
    """Use only the candidate's binaries, an empty HOME and no session bus."""
    assert ops.log
    with tempfile.TemporaryDirectory() as home:
        env = {
            "HOME": home,
            "XDG_RUNTIME_DIR": home,
            "PATH": str(result / "sw/bin"),
            "TERM": "xterm-256color",
            "LANG": "C.UTF-8",
            "WLR_BACKENDS": "headless",
            "WLR_RENDERER": "pixman",
            "WLR_LIBINPUT_NO_DEVICES": "1",
        }
        etc = result / "etc"
        config = Path(home) / "sway.conf"
        config.write_text(
            (etc / "sway/config")
            .read_text()
            .replace(
                "include /etc/sway/config.d/nixos.conf",
                f"include {etc}/sway/config.d/nixos.conf",
            )
        )
        for title, cmd in (
            ("Sway", ["sway", "--validate", "--config", str(config)]),
            (
                "Zellij",
                [
                    "zellij",
                    "--config",
                    str(etc / "framework/zellij/config.kdl"),
                    "setup",
                    "--check",
                ],
            ),
            (
                "Neovim",
                [
                    "nvim",
                    "--headless",
                    "-i",
                    "NONE",
                    "-n",
                    "+lua if vim.v.errmsg ~= '' or not package.loaded['framework'] or vim.fn.exists(':Shortcuts') ~= 2 then vim.cmd('cquit 1') end",
                    "+qa!",
                ],
            ),
        ):
            ops.note("Checking " + title)
            with ops.log.open("ab") as log:
                proc = subprocess.run(
                    cmd,
                    check=False,
                    env=env,
                    cwd=home,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=60,
                )
            if proc.returncode:
                raise ValueError(f"{title} validation failed. See {ops.log.name}.")
