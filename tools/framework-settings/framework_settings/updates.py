"""Local update receipts. Only an explicit, reviewed install can reach sudo."""

import fcntl
import json
import os
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from . import candidate, release
from .backup import stamp
from .model import decode
from .operations import Operations, exclusive
from .resources import regular
from .storage import Session, atomic, repository
from .update_view import ACTIVE, TITLES

DAY = 86400
WEEK = 7 * DAY
INSTALLED_REPO = Path("/etc/framework/repository")
ERRORS = (OSError, RuntimeError, ValueError, subprocess.SubprocessError)


@dataclass(frozen=True)
class UpdateStatus:
    state: str = "idle"
    current: str = "Unknown"
    candidate: str = ""
    message: str = (
        "Look for a newer release in the same stable series. Your session stays open."
    )
    details: str = ""
    timestamp: int = 0
    source: str = ""
    result: str = ""

    @property
    def checked(self) -> str:
        return stamp(self.timestamp) if self.timestamp else ""

    @property
    def ready(self) -> bool:
        return self.state == "ready"


def running(lock: Path) -> bool:
    try:
        with lock.open("rb") as file:
            fcntl.flock(file, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    except FileNotFoundError:
        pass
    return False


class UpdateManager:
    def __init__(self, ops: Operations):
        self.ops = ops
        self.s = ops.session
        self.receipt = self.s.state / "update.json"
        self.link = self.s.state / "candidate"

    def read(self) -> UpdateStatus:
        if not self.receipt.exists():
            return UpdateStatus()
        try:
            data = decode(regular(self.receipt, 16384))
            record = UpdateStatus(**data)
            if (
                not all(type(v) is str for k, v in data.items() if k != "timestamp")
                or type(record.timestamp) is not int
                or not 0 < record.timestamp < 2**35
                or record.state not in TITLES
            ):
                raise ValueError
            return record
        except (ValueError, TypeError):
            return UpdateStatus(
                "failed",
                message="Invalid local update report. Check again to replace it.",
            )

    def fresh(self, record: UpdateStatus) -> bool:
        return 0 <= time.time() - record.timestamp < WEEK and (
            not record.ready
            or (self.link.exists() and str(self.link.resolve()) == record.result)
        )

    def status(self) -> UpdateStatus:
        record = self.read()
        active, profile = self.s.targets()
        current = current_version(active)
        self.s.refresh_verification()
        if record.state in ACTIVE:
            if running(self.s.state / "operation.lock"):
                return record
            return replace(
                record,
                state="stale",
                message="Interrupted. Check your system profile and retry.",
            )
        if self.s.unverified and record.state != "failed":
            return replace(
                record,
                state="blocked",
                current=current,
                message="The last deployment was not verified. Review the system profile and logs before updating.",
            )
        if profile and profile != active:
            if record.state in ("failed", "pending") and record.result == str(profile):
                # GRUB can start a different generation without changing the profile.
                return replace(
                    record,
                    current=current,
                    details=record.details if current == record.current else "",
                )
            # A different profile did not pass this candidate's checks.
            return UpdateStatus(
                state="pending",
                current=current,
                candidate=current_version(profile),
                message="Another generation is selected. Start NixOS to use it, or review the system profile.",
            )
        if record.state == "pending" and active and str(active) == record.result:
            record = replace(
                record,
                state="current",
                current=current,
                candidate="",
                message="The prepared generation is running.",
            )
        if record.state == "pending" or (
            record.state in ("ready", "current")
            and (record.current != current or not self.fresh(record))
        ):
            return replace(
                record,
                state="stale",
                current=current,
                message="The last check is no longer valid. Prepare a fresh update.",
            )
        return replace(record, current=current)

    def save(self, data: UpdateStatus) -> UpdateStatus:
        previous = regular(self.receipt, 16384) if self.receipt.exists() else None
        atomic(self.receipt, json.dumps(asdict(data)).encode(), previous)
        # Release only this job's indirect root. A selected profile is its own root.
        if (
            data.state in ("pending", "failed", "current", "blocked")
            and self.link.is_symlink()
        ):
            self.link.unlink()
        self.ops.note(data.message)
        return data

    def request(self) -> None:
        """Let the installed user unit own long builds, even if the panel closes."""
        self.s.current()
        self.s.check_targets()
        self.s.refresh_verification()
        if self.s.saved != self.s.values:
            raise ValueError("Review unsaved preferences first.")
        if self.s.unverified or self.s.profile_target:
            raise ValueError(
                "Review the last deployment and system profile before updating."
            )
        if not INSTALLED_REPO.is_file() or INSTALLED_REPO.read_text().strip() != str(
            self.s.repo
        ):
            raise ValueError(
                "Open the installed Framework configuration to prepare updates."
            )
        from .session import run

        run("systemctl", "--user", "start", "--no-block", "framework-update.service")

    def prepare(self) -> UpdateStatus:
        self.s.writable()
        with exclusive(self.s), tempfile.TemporaryDirectory() as work:
            self.s.refresh_verification()
            self.ops.start_log("prepare")
            status = self.save(
                UpdateStatus(
                    "checking",
                    current_version(self.s.running_target),
                    timestamp=int(time.time()),
                    message="Checking the installed system and stable channel…",
                )
            )
            try:
                source = candidate.inputs(self.ops)
                version = release.latest(status.current)
                if version == status.current:
                    return self.save(
                        replace(
                            status,
                            state="current",
                            message="You have the latest release in this stable series.",
                        )
                    )
                status = replace(status, candidate=version, source=source)
                assert self.s.running_target
                candidate.space(self.s.running_target, build=True)
                self.save(
                    replace(
                        status,
                        state="building",
                        message="Preparing NixOS in the background. You can close this window.",
                    )
                )
                result = candidate.build(self.ops, version, self.link, Path(work))
                status = self.save(
                    replace(
                        status,
                        state="testing",
                        result=str(result),
                        message="Checking Sway, Zellij and Neovim with a clean home…",
                    )
                )
                candidate.check(self.ops, result)
                if candidate.inputs(self.ops) != source:
                    raise ValueError(
                        "Configuration changed during preparation. Check again."
                    )
                changes = candidate.changes(self.s.running_target, result)
                return self.save(
                    replace(
                        status,
                        state="ready",
                        message="Build and three checks passed. Nothing has been installed.",
                        details="NixOS build  ·  Sway configuration  ·  Zellij setup  ·  Neovim startup\n\n"
                        + changes,
                    )
                )
            except ERRORS as exc:
                return self.save(
                    replace(
                        status,
                        state="blocked"
                        if status.state == "checking" and not status.candidate
                        else "failed",
                        message=str(exc),
                    )
                )

    def install(self, reviewed: UpdateStatus) -> UpdateStatus:
        s = self.s
        s.writable()
        if self.ops.embedded:
            raise ValueError("Install from standalone Framework Config.")
        with exclusive(s), tempfile.TemporaryDirectory() as work:
            if (
                not reviewed.ready
                or self.status() != reviewed
                or not release.compare(reviewed.current, reviewed.candidate)
            ):
                raise ValueError("The reviewed update changed. Check again.")
            self.ops.start_log("install")
            cwd = Path(work)
            expected = (release.url(reviewed.current) + "\n").encode()
            channel = release.url(reviewed.candidate)
            progress = self.save(
                replace(
                    reviewed,
                    state="installing",
                    message="Verifying the exact build before authentication…",
                )
            )
            activated = False
            authenticating = False
            try:
                if candidate.inputs(self.ops) != reviewed.source:
                    raise ValueError(
                        "Configuration changed since preparation. Check again."
                    )
                assert s.running_target
                candidate.space(s.running_target)
                result = candidate.build(
                    self.ops, reviewed.candidate, cwd / "verified", cwd
                )
                if str(result) != reviewed.result:
                    raise ValueError(
                        "Rebuilt system differs from the reviewed build. Prepare it again."
                    )
                candidate.check(self.ops, result)
                authenticating = True
                self.ops.authenticate()
                authenticating = False
                s.refresh_verification()
                if (
                    not self.fresh(reviewed)
                    or candidate.inputs(self.ops) != reviewed.source
                    or self.read() != progress
                ):
                    raise ValueError(
                        "Inputs changed during authentication. Check again."
                    )
                candidate.space(s.running_target)
                self.ops.activate("boot", result, cwd)
                activated = True
                s.record_apply("boot", "verified")
                atomic(s.repo / release.PIN_FILE, (channel + "\n").encode(), expected)
                self.ops.sync_channel(channel, cwd)
                return self.save(
                    replace(
                        reviewed,
                        state="pending",
                        message="Scheduled for the next NixOS boot. Restart when convenient.",
                    )
                )
            except ERRORS as exc:
                # Cancelling the system password prompt leaves a checked build intact.
                if authenticating and self.read() == progress:
                    self.save(reviewed)
                    raise
                note = str(exc)
                if activated:
                    note = (
                        f"Boot profile updated. Check {release.PIN_FILE} for {reviewed.candidate} and retry Sync pinned Nixpkgs channel before rebuilding. "
                        + note
                    )
                self.save(replace(reviewed, state="failed", message=note))
                raise ValueError(note) from exc


def current_version(system: Path | None) -> str:
    try:
        return release.installed(system) if system else "Unknown"
    except (OSError, ValueError):
        return "Unknown"


def background(scheduled: bool) -> None:
    if os.geteuid() == 0:
        raise ValueError("Prepare updates as the logged-in user.")
    s = Session(repository(Path(INSTALLED_REPO.read_text().strip())))

    def no_auth() -> None:
        raise ValueError("Background jobs cannot authenticate.")

    manager = UpdateManager(Operations(s, no_auth))
    previous = manager.status()
    if previous.state in ACTIVE or s.profile_target or s.unverified:
        return
    if scheduled:
        interval = WEEK if previous.state in ("current", "ready") else DAY
        if (
            not (s.active or {}).get("system.autoPrepare")
            or 0 <= time.time() - previous.timestamp < interval
        ):
            return
    status = manager.prepare()
    if (not scheduled or status.state != "current") and (
        not scheduled
        or (status.state, status.candidate, status.message)
        != (previous.state, previous.candidate, previous.message)
    ):
        from .session import query

        query(
            "notify-send",
            "--app-name=Framework Update",
            TITLES[status.state],
            "Open Framework Updates to review the result.",
        )
    if status.state in ("blocked", "failed"):
        raise ValueError(status.message)
