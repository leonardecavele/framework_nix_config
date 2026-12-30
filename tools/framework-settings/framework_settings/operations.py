"""Explicit NixOS operations. Only the authenticated subcommand gets privileges."""

import datetime
import fcntl
import os
import subprocess
import tempfile
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path

from . import release
from .generations import check_mounts
from .model import Values
from .storage import Session, private

STORE = Path("/nix/store")
CURRENT = Path("/run/current-system")
PROFILE = Path("/nix/var/nix/profiles/system")
ENTRY = Path("/etc/nixos/configuration.nix")


@contextmanager
def exclusive(session: Session):
    """Serialize system operations from the GUI, terminal and background job."""
    fd = os.open(
        private(session.state) / "operation.lock",
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
        0o600,
    )
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(
                "A build or system operation is already in progress."
            ) from None
        yield
    finally:
        os.close(fd)


def info(repo: Path) -> str:
    lines = [
        f"Repository   {repo}",
        f"Booted   {Path('/run/booted-system').resolve().name}",
        f"Running   {CURRENT.resolve().name}",
        f"System profile   {PROFILE.readlink() if PROFILE.is_symlink() else 'unavailable'}",
        f"Nixpkgs pin   {(repo / 'nixpkgs-channel').read_text().strip()}",
    ]
    for generation in PROFILE.parent.glob("system-*-link"):
        if generation.resolve() == CURRENT.resolve():
            lines.append("Active generation   " + generation.name)
    for cmd in (
        "nixos-version",
        "nix",
        "nvim",
        "python3",
        "sway",
        "kitty",
        "zellij",
        "git",
        "rustc",
        "gcc",
    ):
        try:
            result = subprocess.run(
                [cmd] + ([] if cmd == "nixos-version" else ["--version"]),
                capture_output=True,
                timeout=3,
                check=True,
            )
            lines.append(result.stdout.decode(errors="replace").splitlines()[0])
        except (OSError, subprocess.SubprocessError, IndexError):
            lines.append(cmd + "   unavailable")
    return "\n".join(lines)


def snapshot(system: Path, s: Session) -> Values:
    return s.schema.load((system / "etc/framework/settings.json").read_bytes())


class Operations:
    def __init__(
        self, session: Session, authenticate: Callable[[], None], embedded: bool = False
    ):
        self.session = session
        self.authenticate = authenticate
        self.embedded = embedded
        self.log: Path | None = None
        self.verified: bytes | None = None
        self.status = "Ready"

    def note(self, text: str) -> None:
        self.status = text
        if self.log:
            with self.log.open("a") as out:
                out.write(text + "\n")

    def command(self, argv: list[str], cwd: Path) -> None:
        assert self.log
        self.note(" ".join(argv))
        # Keep build logs even if the client terminal disconnects.
        with (
            self.log.open("ab") as log,
            subprocess.Popen(
                argv,
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                # Keep sudo on the terminal authenticated by sudo -v.
                start_new_session=argv[0] != "sudo",
            ) as process,
        ):
            code = process.wait()
            if code:
                reason = f"signal {-code}" if code < 0 else f"exit {code}"
                raise ValueError(f"{argv[0]} failed ({reason}). See {self.log.name}.")

    def entry(self) -> Path:
        # Keep machine-specific overrides from the system wrapper (e.g. ESP mount).
        if ENTRY.is_file() and Path("/etc/framework/repository").is_file():
            installed = Path(
                Path("/etc/framework/repository").read_text().strip()
            ).resolve()
            if installed == self.session.repo:
                return ENTRY
        return self.session.repo / "configuration.nix"

    def start_log(self, action: str) -> None:
        name = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        self.log = private(self.session.state) / f"{name}-{action}.log"
        self.log.touch(mode=0o600, exist_ok=False)

    def run(self, action: str, reviewed_pin: str = "") -> str:
        with exclusive(self.session):
            return self._run(action, reviewed_pin)

    def _run(self, action: str, reviewed_pin: str) -> str:
        s = self.session
        s.trusted()
        if action not in ("build", "switch", "boot", "rollback", "update"):
            raise ValueError("Unknown operation")
        if self.embedded and action in ("switch", "rollback"):
            raise ValueError(
                "Live changes are disabled in Neovim. Use a standalone TTY."
            )
        applying = action in ("switch", "boot")
        self.verified = self.log = None
        version = "" if action == "rollback" else release.pinned(s.repo)
        if reviewed_pin and reviewed_pin != version:
            raise ValueError(
                "Nixpkgs pin changed during review. Check the new version."
            )
        if applying or action == "rollback":
            s.check_targets()
        if action in ("build", "switch", "boot"):
            s.save()
        self.start_log(action)
        if applying:
            s.record_apply(action, "building")
        try:
            with tempfile.TemporaryDirectory() as work:
                message = self.execute(action, Path(work), version)
            if applying:
                s.record_apply(action, "verified")
            self.note(message)
            return message
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            # Keep the activation error visible even when the log disk is full.
            try:
                if applying:
                    s.record_apply(action, "failed")
                self.note(f"FAILED · {exc}")
            except OSError as log_error:
                raise ValueError(f"{exc} Could not update log: {log_error}") from exc
            raise

    def execute(self, action: str, cwd: Path, version: str) -> str:
        s = self.session
        sudo = ["sudo", "-n", "--"]
        if action == "update":
            self.authenticate()
            s.trusted()
            self.sync_channel(release.url(version), cwd)
            return "Root channel synchronized. Build separately to use it."
        if action == "rollback":
            previous = PROFILE.readlink()
            check_mounts()
            self.authenticate()
            s.trusted()
            s.check_targets()
            if PROFILE.readlink() != previous:
                raise ValueError(
                    "System profile changed. Review the rollback target again."
                )
            check_mounts()
            try:
                self.command(
                    sudo + ["nixos-rebuild", "switch", "--rollback", "--no-reexec"], cwd
                )
                if (
                    PROFILE.readlink() == previous
                    or PROFILE.resolve() != CURRENT.resolve()
                ):
                    raise ValueError("Unexpected system generation")
            except (OSError, ValueError) as exc:
                raise ValueError(
                    "Rollback may be partial. Check the system profile and boot menu."
                ) from exc
            return "Rolled back the system. Saved preferences are unchanged."
        s.current()
        self.command(
            ["nixos-rebuild", "build", "-I", f"nixos-config={self.entry()}"], cwd
        )
        result = self.verify(cwd / "result")
        if release.installed(result) != version or release.pinned(s.repo) != version:
            raise ValueError(
                "Build differs from the reviewed Nixpkgs pin. Check NIX_PATH and rebuild."
            )
        s.current()
        if action == "build":
            self.verified = s.raw
            return f"Built {result.name}. No activation."
        s.check_targets()
        check_mounts(result / "etc/framework/esp")
        self.authenticate()
        s.trusted()
        s.current()
        s.check_targets()
        if release.pinned(s.repo) != version:
            raise ValueError("Nixpkgs pin changed during authentication. Review again.")
        return self.activate(action, result, cwd)

    def sync_channel(self, url: str, cwd: Path) -> None:
        if release.pinned(self.session.repo) != release.version_of(url):
            raise ValueError(
                "Nixpkgs pin changed. Review channel synchronization again."
            )
        sudo = ["sudo", "-n", "--", "nix-channel"]
        self.command(sudo + ["--add", url, "nixos"], cwd)
        self.command(sudo + ["--update", "nixos"], cwd)

    def verify(self, path: Path) -> Path:
        s = self.session
        result = path.resolve(strict=True)
        if (
            result.parent != STORE
            or not (result / "bin/switch-to-configuration").is_file()
        ):
            raise ValueError("Build did not return a NixOS system")
        if snapshot(result, s) != s.saved or (
            result / "etc/framework/repository"
        ).read_text().strip() != str(s.repo):
            raise ValueError(
                "Built profile uses different preferences or repository. Check the system entry point."
            )
        return result

    def activate(self, action: str, result: Path, cwd: Path) -> str:
        s = self.session
        sudo = ["sudo", "-n", "--"]
        check_mounts(result / "etc/framework/esp")
        s.record_apply(action, "activating")
        self.note(
            f"Applying {result}. If interrupted, inspect the system profile from a TTY."
        )
        try:
            self.command(
                sudo + ["nixos-rebuild", action, "--store-path", str(result)], cwd
            )
            if PROFILE.resolve() != result or (
                action == "switch" and CURRENT.resolve() != result
            ):
                raise ValueError("Profile verification failed")
        except (OSError, ValueError) as exc:
            raise ValueError(
                "Possible partial activation. Inspect logs and the system profile. Use Rollback or boot a previous generation."
            ) from exc
        self.verified = s.raw
        return ("Running " if action == "switch" else "Selected for next boot: ") + str(
            PROFILE.readlink()
        )
