"""Path-scoped Git operations. No checkout, reset, auto-merge or forced update."""

import os
import re
import subprocess
from dataclasses import dataclass

from . import release
from .resources import regular
from .storage import PREFERENCES, Session, atomic, private


@dataclass(frozen=True)
class Review:
    head: str
    diff: str
    data: bytes
    path: str = PREFERENCES


class Git:
    def __init__(self, session: Session):
        self.session = session
        self.pending = session.state / "pending-push"

    def run(self, *args: str) -> bytes:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["GIT_TERMINAL_PROMPT"] = "0"
        try:
            proc = subprocess.run(
                ["git", "--no-pager", *args],
                cwd=self.session.repo,
                capture_output=True,
                check=False,
                stdin=subprocess.DEVNULL,
                timeout=45,
                env=env,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError(
                f"Git {args[0]} timed out. Check the network and authentication."
            ) from exc
        if proc.returncode:
            # Remotes can contain credentials. Do not copy their output to logs.
            raise ValueError(
                f"Git {args[0]} failed. Check identity, repository state, authentication and connectivity."
            )
        return proc.stdout

    def text(self, *args: str) -> str:
        return self.run(*args).decode(errors="replace").strip()

    def history(self) -> dict[str, str]:
        lines = self.text("log", "-80", "--format=%H %cs %s", "--", PREFERENCES)
        return {line[:40]: line[41:] for line in lines.splitlines()}

    def version(self, ref: str) -> bytes:
        if not re.fullmatch("[0-9a-f]{40,64}", ref):
            raise ValueError("Invalid history revision")
        return self.run("show", f"{ref}:{PREFERENCES}")

    def main(self) -> str:
        if (
            self.text("rev-parse", "--show-toplevel") != str(self.session.repo)
            or self.text("branch", "--show-current") != "main"
        ):
            raise ValueError("Publishing requires the repository root on main")
        return self.text("rev-parse", "HEAD")

    def review(self, verified: bytes) -> Review:
        s = self.session
        s.writable()
        s.current()
        head = self.main()
        if (
            s.values != s.saved
            or s.raw != verified
            or verified != s.schema.encode(s.saved)
        ):
            raise ValueError("Build the exact saved preferences before publishing")
        if self.version(head) != s.original or self.text(
            "diff", "--cached", "--name-only", "--", PREFERENCES
        ):
            raise ValueError(
                "Preferences already had changes outside this session. They will not be staged."
            )
        diff = self.text(
            "diff", "--no-ext-diff", "--no-textconv", "HEAD", "--", PREFERENCES
        )
        if not diff:
            raise ValueError("No preference changes to commit")
        return Review(head, diff, verified)

    def review_pin(self, version: str) -> Review:
        s = self.session
        s.trusted()
        s.check_targets()
        head = self.main()
        path = release.PIN_FILE
        data = (release.url(version) + "\n").encode()
        if (
            not s.next_target
            or release.installed(s.next_target) != version
            or regular(s.repo / path, 512) != data
            or self.text("diff", "--cached", "--name-only", "--", path)
        ):
            raise ValueError("Check the installed release, pin and staging area first.")
        diff = self.text("diff", "--no-ext-diff", "--no-textconv", "HEAD", "--", path)
        if not diff:
            raise ValueError("No release change to commit")
        return Review(head, diff, data, path)

    def commit(self, review: Review, message: str) -> str:
        if not message.strip() or len(message) > 120 or not message.isprintable():
            raise ValueError("Enter a short commit subject without secrets")
        current = (
            self.review_pin(release.version_of(review.data.decode().strip()))
            if review.path == release.PIN_FILE
            else self.review(review.data)
        )
        if current != review:
            raise ValueError("Git changed since review. Inspect the new diff.")
        private(self.session.state)
        if self.pending.exists():
            raise ValueError("Resolve the previous pending push first")
        self.run("commit", "--only", "-m", message, "--", review.path)
        head = self.main()
        if (
            self.run("show", f"{head}:{review.path}") != review.data
            or self.text("rev-parse", "HEAD^") != review.head
            or self.text("diff", "--name-only", review.head, head) != review.path
        ):
            raise ValueError("Unexpected local commit. Push stopped for inspection.")
        if review.path == PREFERENCES:
            self.session.original = review.data
        atomic(self.pending, head.encode())
        return head

    def push(self, head: str) -> None:
        self.session.writable()
        if self.main() != head or regular(self.pending, 128) != head.encode():
            raise ValueError("Local main changed. Inspect it before publishing.")
        if self.text("diff", "--name-only", head + "^", head) not in (
            PREFERENCES,
            release.PIN_FILE,
        ):
            raise ValueError("Unexpected changes in the pending commit")
        # ls-remote consults the fetch URL. A pushurl can redirect the write
        # or fan it out to additional repositories the user did not review.
        fetch = self.text("remote", "get-url", "--all", "origin").splitlines()
        destinations = self.text(
            "remote", "get-url", "--push", "--all", "origin"
        ).splitlines()
        if len(fetch) != 1 or destinations != fetch:
            raise ValueError(
                "Unexpected push destination. Check origin's fetch and push URLs before retrying."
            )
        remote = self.text("ls-remote", "--heads", "origin", "refs/heads/main").split()
        if remote and remote[0] == head:
            self.pending.unlink()
            return
        if not remote or remote[0] != self.text("rev-parse", head + "^"):
            raise ValueError(
                "Remote main diverged or is unavailable. The local commit is safe. No merge or rebase attempted."
            )
        self.run("push", "--no-follow-tags", "origin", f"{head}:refs/heads/main")
        self.pending.unlink()
