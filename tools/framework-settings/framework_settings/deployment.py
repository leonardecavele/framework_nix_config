"""Review and execute an explicit user decision. Never infer consent from a save."""

import asyncio
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from . import hardware, release, resources
from .model import Values, changes, display
from .operations import Operations
from .plan import plan
from .storage import Session
from .updates import UpdateManager, UpdateStatus
from .vcs import Git

OPERATIONS = {
    "apply": "Save & Apply",
    "save": "Save only",
    "build": "Build only",
    "switch": "Build & Apply",
    "boot": "Apply on next boot",
    "rollback": "Roll back the system",
    "update": "Sync pinned Nixpkgs channel",
}
WARNINGS = {
    "switch": "Live activation can end Sway, Kitty, Zellij and Neovim. Prefer next boot for desktop changes.",
    "boot": "Updates the boot menu and system profile. Leaves the running session in place.",
    "build": "Save and build in a temporary directory. No activation.",
    "save": "Save preferences to the clone without building.",
    "rollback": "Switch to the previous system profile now. The session may close. Preferences on disk stay unchanged.",
    "update": "Replace the root nixos channel subscription with the exact repository pin and refresh it. No upgrade or activation.",
}


def summary(old: Values, new: Values) -> str:
    return (
        "\n".join(
            f"{key}    {display(old.get(key, '?'))}  →  {display(v)}"
            for key, v in changes(old, new).items()
        )
        or "No differences"
    )


class View(Protocol):
    def notice(self, message: str) -> None: ...

    def authenticate(self) -> None: ...

    async def review(
        self,
        title: str,
        body: str,
        confirm: str = "",
        prompt: str | None = None,
        secondary: str = "",
    ) -> str | None: ...

    async def start_progress(self) -> Callable[[], None]: ...


class Deployment:
    """One review path for both frontends. Views supply prompts and progress."""

    def __init__(
        self,
        view: View,
        session: Session,
        embedded: bool,
        authenticate: Callable[[], None],
    ) -> None:
        self.view = view
        self.s = session
        self.schema = session.schema
        self.issues = self.schema.issues(session.values)
        self.git = Git(session)
        self.ops = Operations(session, authenticate, embedded)
        self.updates = UpdateManager(self.ops)

    def operations(self) -> dict[str, str]:
        if self.s.readonly:
            return {}
        return {
            key: label
            for key, label in OPERATIONS.items()
            if not self.ops.embedded or key not in ("switch", "rollback")
        }

    async def prepare_update(self) -> None:
        await asyncio.to_thread(self.updates.request)
        self.view.notice("Check requested. You can close this panel while it runs.")

    async def update_report(self) -> None:
        from .maintenance import update_summary

        status = self.updates.status()
        report = await asyncio.to_thread(update_summary, status, self.s.active or {})
        save = await self.view.review(
            "Update report",
            report,
            "Export private copy" if not self.s.readonly else "",
        )
        if save and not self.s.readonly:
            from .storage import atomic, private

            path = private(self.s.state) / f"report-{time.time_ns()}.txt"
            atomic(path, (report + "\n").encode())
            await self.view.review("Report saved locally", str(path))

    async def install_update(self, status: UpdateStatus) -> None:
        from .maintenance import update_summary

        self.s.writable()
        if self.ops.embedded or not status.ready or status != self.updates.status():
            raise ValueError("Reopen Framework Updates and review the current build.")
        report = await asyncio.to_thread(update_summary, status, self.s.active or {})
        if not await self.view.review(
            "Install on next NixOS boot?",
            "Updates the system profile and GRUB, saves nixpkgs-channel locally and synchronizes the root nixos channel. "
            "Your session stays open. No restart, Git push or generation cleanup. "
            "Choose a previous generation in GRUB if necessary.\n\n"
            + report
            + f"\n\nReviewed build\n{status.result}",
            "Install for next boot",
        ):
            return
        done = await self.view.start_progress()
        try:
            installed = await asyncio.to_thread(self.updates.install, status)
        finally:
            done()
            self.s.refresh_active()
        self.view.notice(installed.message)
        if await self.view.review(
            "Ready for next boot",
            installed.message
            + "\nThe release is saved locally. Review the pin if you want to publish it on main. Your personal channels and project files are unchanged.",
            "Review Git diff",
        ):
            await self.publish(installed.candidate)

    def report(self) -> str:
        s = self.s
        pending = (
            summary(s.active, s.values)
            if s.active
            else "Active snapshot unavailable. Draft overrides follow.\n"
            + summary(self.schema.defaults, s.values)
        )
        if s.profile_target:
            pending += f"\n\nNext system profile (boot selection may differ)\n{s.profile_target}\n"
            pending += (
                summary(s.scheduled, s.values)
                if s.scheduled
                else "Profile settings unknown"
            )
        return (
            f"{s.repo}\n\nUnsaved\n{summary(s.saved, s.values)}\n\nCompared with running system\n{pending}\n\nValidation\n"
            + ("\n".join(map(str, self.schema.issues(s.values))) or "Valid")
        )

    async def export(self) -> None:
        path = await self.view.review(
            "Export portable preferences",
            "Local resource IDs are reset. Existing files are never replaced.",
            "Export",
            str(Path.home() / "framework-preferences.json"),
        )
        if path:
            await asyncio.to_thread(self.s.export, Path(path).expanduser())
            self.view.notice("Exported " + path)

    async def show_log(self, path: Path) -> None:
        data = resources.regular(path, 32 * 1024**2)
        await self.view.review(path.name, data.decode(errors="replace")[-80000:])

    async def operation(self, requested: str) -> None:
        s = self.s
        s.writable()
        s.refresh_active()
        decision = plan(s, self.ops.embedded)
        automatic = requested == "apply"
        action = decision.action if automatic else requested
        validate = action not in ("rollback", "update")
        issues = ""
        if validate:
            s.current()
            self.issues = await asyncio.to_thread(s.schema.issues, s.values)
            if self.issues:
                issues = "\n\n" + "\n".join(map(str, self.issues))
            if any(i.level == "error" for i in self.issues):
                await self.view.review("Resolve errors first", issues)
                return
        if automatic and action == "none":
            await self.view.review("No rebuild needed", decision.effect + issues)
            return
        pinned = (
            release.pinned(s.repo)
            if action in ("build", "boot", "switch", "update")
            else ""
        )
        if automatic:
            title = (
                "Review changes    /    "
                + {"boot": "Next boot", "switch": "Apply now", "save": "Save only"}[
                    action
                ]
            )
            body = decision.summary(s) + issues
            if s.unverified:
                body = (
                    "The last application could not be verified. Check the private log before retrying.\n\n"
                    + body
                )
        else:
            body = WARNINGS[action] + "\n\n"
            title = OPERATIONS[action]
            if validate:
                body += self.report()
            elif action == "update":
                body += release.url(pinned)
        if action in ("switch", "boot", "build"):
            if (
                action != "build"
                and s.values["system.retention"]
                and (
                    not s.active
                    or any(
                        s.values[k] != s.active.get(k)
                        for k in ("system.retention", "system.keep", "system.rescue")
                    )
                )
            ):
                from .maintenance import preview

                try:
                    candidates = await asyncio.to_thread(preview, s.values)
                except (ValueError, OSError):
                    if not await self.view.review(
                        "Check protected generations",
                        "Reading GRUB requires administrator access. This preview cannot delete generations.",
                        "Read menu",
                    ):
                        return
                    self.view.authenticate()
                    candidates = await asyncio.to_thread(preview, s.values, True)
                body += (
                    "\n\nWeekly retention   /   current profile before rebuild\n"
                    + candidates
                )
            body += f"\n\nNixpkgs pin   {pinned}\nFull NixOS configuration   {self.ops.entry()}\nReview other changes in this trusted checkout before authenticating."
        primary = (
            "Save & Apply" if automatic and action != "save" else OPERATIONS[action]
        )
        secondary = (
            "Save only"
            if automatic and action != "save" and s.values != s.saved
            else ""
        )
        choice = await self.view.review(title, body, primary, secondary=secondary)
        if not choice:
            return
        if action == "save" or choice == "secondary":
            await asyncio.to_thread(s.save)
            s.refresh_active()
            self.view.notice("Saved only. No rebuild or activation. F2 to review.")
            return

        done = await self.view.start_progress()
        error = ""
        try:
            result = await asyncio.to_thread(self.ops.run, action, pinned)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            error = str(exc)
            result = ""
        finally:
            done()
            s.refresh_active()
        if error:
            state = (
                "Preferences saved. Application not verified."
                if s.saved == s.values and action in ("switch", "boot")
                else "Operation stopped."
            )
            self.view.notice(state + "  F3 logs   ·   F2 review")
            log = self.ops.log
            if (
                await self.view.review(
                    state,
                    error + "\n\nCorrect the issue, then review and retry.",
                    "View log" if log else "",
                )
                and log
            ):
                await self.show_log(log)
            return

        applied = action in ("switch", "boot")
        self.view.notice(result)
        if not applied and not (self.ops.verified and s.original != s.raw):
            await self.view.review("Operation complete", result)
            return
        if action == "boot":
            result += "\n\nThe new configuration will be ready on the next NixOS boot."
            if "bootloader.theme" in decision.keys:
                result += (
                    " Your GRUB theme will appear the next time you start the computer."
                )
            if s.values["bootloader.default"] == "windows":
                result += " Choose NixOS manually if Windows is the default."
        elif action == "switch":
            result += "\n\nReopen affected applications or start a new session to reload their settings."
        choice = await self.view.review(
            "Changes applied successfully" if applied else "Build complete",
            result
            + "\n\nGit is optional. Review the diff before committing and pushing preferences to main.",
            "Review Git diff",
            secondary="Restart now…"
            if action == "boot" and not self.ops.embedded
            else "",
        )
        if choice == "yes":
            await self.publish()
        elif choice == "secondary" and await self.view.review(
            "Restart this computer now?",
            "Save your work first. This will close the entire session. Git will stay unchanged.",
            "Restart now",
        ):
            s.check_targets()
            s.current()
            if s.scheduled != s.saved and not (
                s.active == s.saved and not s.profile_target
            ):
                raise ValueError(
                    "The next system is no longer verified. Check the profile."
                )
            await asyncio.to_thread(hardware.power_action, "reboot")

    async def publish(self, version: str = "") -> None:
        try:
            if version:
                review = await asyncio.to_thread(self.git.review_pin, version)
            else:
                review = await asyncio.to_thread(
                    self.git.review, self.ops.verified or b""
                )
            message = await self.view.review(
                "Commit release pin on main"
                if version
                else "Commit preferences on main",
                review.diff
                + f"\n\nOnly {review.path} will be committed. Check that the diff contains no private data.",
                "Commit",
                f"Update NixOS to {version}"
                if version
                else "Update Framework preferences",
            )
            if not message:
                return
            sha = await asyncio.to_thread(self.git.commit, review, message)
            if not await self.view.review(
                "Push to origin/main?",
                f"Local commit {sha} is ready. You can also push later from Actions.",
                "Push",
            ):
                self.view.notice("Committed locally. Push later from Actions.")
                return
            await asyncio.to_thread(self.git.push, sha)
            self.view.notice("Pushed " + sha[:10] + " to main")
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            pending = (
                "\nCommit kept locally. Use Actions → Retry pending push."
                if self.git.pending.exists()
                else ""
            )
            await self.view.review(
                "Git stopped   /   Local system unchanged", str(exc) + pending
            )
