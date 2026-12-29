"""Repository discovery, optimistic file transactions and private recovery drafts."""

import fcntl
import hashlib
import os
import tempfile
from pathlib import Path

from .model import Schema, Values, changes, decode
from .resources import regular

PREFERENCES = "settings/preferences.json"
ACTIVE = Path("/run/current-system/etc/framework/settings.json")
PROFILE = Path("/nix/var/nix/profiles/system")
LIMIT = 131072


def repository(explicit: Path | None = None) -> Path:
    hint = Path("/etc/framework/repository")
    configured = os.environ.get("FRAMEWORK_SETTINGS_REPO")
    path = explicit or (Path(configured) if configured else None)
    if path is None:
        path = (
            Path(hint.read_text().strip())
            if hint.is_file()
            else Path.home() / "framework_nix_config"
        )
    root = path.expanduser().resolve()
    if (
        not (root / "configuration.nix").is_file()
        or not (root / PREFERENCES).is_file()
        or (root / "settings").is_symlink()
    ):
        raise ValueError(
            f"No Framework configuration at {root}. Specify --repo /path/to/clone."
        )
    return root


def private(path: Path) -> Path:
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if (
        path.is_symlink()
        or path.stat().st_uid != os.getuid()
        or path.stat().st_mode & 0o077
    ):
        raise ValueError(f"Expected a private directory owned by you: {path}")
    return path


def atomic(path: Path, data: bytes, expected: bytes | None = None) -> None:
    """Compare under the same directory lock as every other Settings writer."""
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(parent, fcntl.LOCK_EX)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete_on_close=False) as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            if expected is not None:
                if regular(path, LIMIT) != expected or path.stat().st_nlink != 1:
                    raise ValueError(
                        "File changed externally or is hard-linked. Keep your draft and reopen Settings."
                    )
                os.replace(tmp.name, path)
            else:
                os.link(tmp.name, path)
            os.fsync(parent)
    finally:
        os.close(parent)


class Session:
    def __init__(
        self,
        repo: Path,
        readonly: bool = False,
        active: Path = ACTIVE,
        profile: Path = PROFILE,
    ) -> None:
        self.repo = repository(repo)
        self.readonly = readonly
        self.schema = Schema(self.repo / "settings")
        self.contract = self.contract_bytes()
        self.path = self.repo / PREFERENCES
        self.raw = regular(self.path, LIMIT)
        self.original = self.raw
        self.saved = self.schema.load(self.raw)
        self.values = self.saved.copy()
        self.active_path = active
        self.profile = profile
        self.profile_target: Path | None = None
        self.scheduled: Values | None = None
        self.active: Values | None = None
        state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
        self.state = (
            state
            / "framework-settings"
            / hashlib.sha256(os.fsencode(self.repo)).hexdigest()[:16]
        )
        self.draft = self.state / f"draft-{os.getpid()}-{os.urandom(4).hex()}.json"

        self.receipt = self.state / "last-apply"
        self.unverified = self.last_phase = ""
        self.refresh_active()

    def targets(self) -> tuple[Path | None, Path | None]:
        try:
            running = self.active_path.parents[2].resolve(strict=True)
            return running, self.profile.resolve(strict=True)
        except (OSError, RuntimeError):
            return None, None

    def check_targets(self) -> None:
        if self.targets() != (self.running_target, self.next_target):
            raise ValueError(
                "The running system or next boot profile changed. Review changes again."
            )

    def record_apply(self, action: str, phase: str) -> None:
        # A failed switch can leave both profile links pointing to the result.
        # Keep a private receipt so equality alone cannot turn it into success.
        private(self.state)
        previous = regular(self.receipt, 256) if self.receipt.exists() else None
        digest = hashlib.sha256(self.raw).hexdigest()
        atomic(self.receipt, f"{digest} {action} {phase}".encode(), previous)

    def snapshot(self, path: Path) -> Values | None:
        try:
            return self.schema.load(regular(path.resolve(), LIMIT))
        except (OSError, ValueError, RuntimeError):
            return None

    def refresh_active(self) -> None:
        self.running_target, self.next_target = self.targets()
        self.active = self.snapshot(self.active_path)
        self.profile_available = self.next_target is not None
        self.profile_target = self.scheduled = None
        if self.next_target and self.next_target != self.running_target:
            self.profile_target = self.next_target
            self.scheduled = self.snapshot(
                self.next_target / "etc/framework/settings.json"
            )
        self.refresh_verification()

    def refresh_verification(self) -> None:
        """Read another session's deployment result without changing reviewed targets."""
        result = ("", "")
        if self.receipt.exists():
            try:
                digest, action, phase = regular(self.receipt, 256).decode().split()
                if (
                    digest == hashlib.sha256(self.raw).hexdigest()
                    and phase != "verified"
                ):
                    result = (action, phase)
            except (OSError, ValueError):
                result = ("boot", "unknown")
        self.unverified, self.last_phase = result

    def writable(self) -> None:
        if self.readonly:
            raise ValueError("Read-only consultation")
        if (self.repo / "settings").is_symlink():
            raise ValueError("Refusing to follow a settings directory symlink")

    def trusted(self) -> None:
        """Check the checkout boundary before a system operation, including after sudo."""
        self.writable()
        for path in (
            self.repo,
            self.repo / "settings",
            self.repo / "configuration.nix",
            self.path,
        ):
            info = path.lstat()
            if path.is_symlink() or info.st_uid != os.getuid() or info.st_mode & 0o022:
                raise ValueError(
                    f"Use an owned, non-symlink checkout, not writable by group or others: {path}"
                )

    def contract_bytes(self) -> tuple[bytes, bytes]:
        directory = self.repo / "settings"
        return regular(directory / "schema.json"), regular(directory / "themes.json")

    def current(self) -> None:
        self.writable()
        if self.contract_bytes() != self.contract:
            raise ValueError(
                "Settings definitions changed. Keep your draft and reopen Settings."
            )
        if regular(self.path, LIMIT) != self.raw:
            raise ValueError(
                "Preferences changed on disk. Keep your draft and reopen Settings."
            )

    def edit(self, updates: Values) -> None:
        self.writable()
        from .model import normalized

        result = self.values | normalized(updates)
        for key, value in updates.items():
            self.schema.check(key, value)
        if result != self.saved:
            private(self.state)
            previous = regular(self.draft, LIMIT) if self.draft.exists() else None
            atomic(self.draft, self.schema.encode(result), previous)
        else:
            self.draft.unlink(missing_ok=True)
        self.values = result

    def reset(self, scope: str = "") -> Values:
        return changes(
            self.values,
            {
                k: v
                for k, v in self.schema.defaults.items()
                if not scope or k == scope or k.startswith(scope + ".")
            },
        )

    def save(self) -> None:
        self.writable()
        self.current()
        self.schema.validate(self.values)
        if self.values != self.saved or decode(self.raw)["version"] == 0:
            raw = self.schema.encode(self.values)
            atomic(self.path, raw, self.raw)
            self.saved = self.values.copy()
            self.raw = raw
        self.draft.unlink(missing_ok=True)

    def drafts(self) -> list[Path]:
        return sorted(
            self.state.glob("draft-*.json"),
            key=lambda path: path.lstat().st_mtime,
            reverse=True,
        )

    def imported(self, raw: bytes) -> Values:
        result = self.schema.load(raw)
        self.schema.validate(result)
        return result

    def export(self, path: Path) -> None:
        self.writable()
        self.schema.validate(self.values)
        portable = {
            key: (
                self.schema.defaults[key]
                if self.schema.fields[key]["type"] in ("wallpaper", "theme")
                and value.startswith("local-")
                else value
            )
            for key, value in self.values.items()
        }
        atomic(path, self.schema.encode(portable))
