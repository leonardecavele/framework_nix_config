import asyncio
import subprocess
from pathlib import Path

import pytest
from framework_settings import generations, operations
from framework_settings.operations import Operations
from framework_settings.storage import PREFERENCES, Session
from framework_settings.vcs import Git


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


@pytest.fixture
def remote(repo: Path, tmp_path: Path) -> Path:
    bare = tmp_path / "origin.git"
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "Settings Test")
    git(repo, "config", "user.email", "settings@example.invalid")
    git(repo, "add", "settings")
    git(repo, "commit", "-m", "Initial preferences")
    git(tmp_path, "init", "-b", "main", "--bare", str(bare))
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-u", "origin", "main")
    return bare


def test_publish_and_history(session: Session, remote: Path) -> None:
    repo = session.repo
    vcs = Git(session)
    original = vcs.main()
    (repo / "unrelated").write_text("private\n")
    git(repo, "add", "unrelated")
    session.edit({"desktop.gaps": 7})
    session.save()
    with pytest.raises(ValueError):
        vcs.review(b"not verified")
    review = vcs.review(session.raw)
    assert "desktop.gaps" in review.diff and "private" not in review.diff
    commit = vcs.commit(review, "Change desktop spacing")
    assert git(repo, "diff", "--cached", "--name-only") == "unrelated"
    assert git(repo, "diff", "--name-only", original, commit) == PREFERENCES
    offline = remote.with_suffix(".offline")
    remote.rename(offline)
    with pytest.raises(ValueError):
        vcs.push(commit)
    assert vcs.pending.read_text() == commit and vcs.main() == commit
    assert len(vcs.history()) == 2
    remote = offline.rename(remote)
    vcs.push(commit)
    assert git(remote, "rev-parse", "main") == commit and not vcs.pending.exists()
    session.edit(session.imported(vcs.version(original)))
    assert session.values["desktop.gaps"] == 0 and session.saved["desktop.gaps"] == 7


def test_preexisting_edits_and_divergence(
    session: Session, remote: Path, tmp_path: Path
) -> None:
    vcs = Git(session)
    session.edit({"desktop.gaps": 6})
    session.save()
    reopened = Session(session.repo)
    with pytest.raises(ValueError, match="outside"):
        Git(reopened).review(reopened.raw)
    other = tmp_path / "other"
    git(tmp_path, "clone", str(remote), str(other))
    git(
        other,
        "-c",
        "user.name=Other",
        "-c",
        "user.email=other@example.invalid",
        "commit",
        "--allow-empty",
        "-m",
        "Concurrent change",
    )
    git(other, "push")
    commit = vcs.commit(vcs.review(session.raw), "Change gaps")
    with pytest.raises(ValueError, match="diverged"):
        vcs.push(commit)
    assert git(remote, "rev-parse", "main") == git(other, "rev-parse", "HEAD")


@pytest.fixture
def system(session: Session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # Each command is intercepted by the test. No host paths or privileges.
    store = tmp_path / "store"
    system = store / "fake-system"
    (system / "bin").mkdir(parents=True)
    (system / "bin/switch-to-configuration").touch()
    etc = system / "etc/framework"
    etc.mkdir(parents=True)
    version = (
        (session.repo / "nixpkgs-channel").read_text().strip().rsplit("nixos-", 1)[1]
    )
    (etc / "release").write_text(f"{version}\n{version}\n")
    (etc / "repository").write_text(str(session.repo))
    (etc / "esp").write_text("/boot")
    monkeypatch.setattr(generations, "ESP", etc / "esp")
    monkeypatch.setattr(generations.os.path, "ismount", lambda path: path == "/boot")
    (etc / "settings.json").write_bytes(session.raw)
    monkeypatch.setattr(operations, "STORE", store)
    monkeypatch.setattr(operations, "PROFILE", tmp_path / "profile")
    monkeypatch.setattr(operations, "CURRENT", tmp_path / "running")
    monkeypatch.setattr(operations, "ENTRY", tmp_path / "absent")
    return system


@pytest.mark.parametrize("action", ["build", "boot", "switch"])
def test_activation_order(
    session: Session, system: Path, monkeypatch: pytest.MonkeyPatch, action: str
) -> None:
    calls = []
    ops = Operations(session, lambda: calls.append(["auth"]))

    def command(argv: list[str], cwd: Path) -> None:
        calls.append(argv)
        if argv[0] == "sudo":
            operations.PROFILE.symlink_to(system)
            if action == "switch":
                operations.CURRENT.symlink_to(system)
        else:
            (cwd / "result").symlink_to(system)

    monkeypatch.setattr(ops, "command", command)
    ops.run(action)
    assert calls[0] == [
        "nixos-rebuild",
        "build",
        "-I",
        f"nixos-config={session.repo}/configuration.nix",
    ]
    assert calls[1:] == (
        []
        if action == "build"
        else [
            ["auth"],
            ["sudo", "-n", "--", "nixos-rebuild", action, "--store-path", str(system)],
        ]
    )
    assert ops.verified == session.raw
    assert ops.log and ops.log.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize(
    "failure", ["build", "stale", "switch", "profile", "interrupt"]
)
def test_fail_closed(
    session: Session, system: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    privileged = []
    ops = Operations(session, lambda: privileged.append(True))

    def command(argv: list[str], cwd: Path) -> None:
        if argv[0] == "sudo":
            if failure == "switch":
                raise ValueError("configuration activation failed")
            return
        if failure == "build":
            raise ValueError("invalid Nix")
        if failure == "stale":
            (system / "etc/framework/settings.json").write_bytes(
                session.schema.encode(session.values | {"desktop.gaps": 7})
            )
        if failure == "interrupt":
            session.path.write_bytes(session.raw + b"\n")
        (cwd / "result").symlink_to(system)

    monkeypatch.setattr(ops, "command", command)
    with pytest.raises(ValueError):
        ops.run("switch")
    assert bool(privileged) == (failure in ("switch", "profile"))
    assert not ops.verified and ops.log and "FAILED" in ops.log.read_text()
    if privileged:
        assert "partial" in ops.log.read_text()


def test_embedded_activation_is_disabled(session: Session) -> None:
    ops = Operations(session, lambda: pytest.fail("Unexpected sudo"), True)
    with pytest.raises(ValueError, match="disabled"):
        ops.run("switch")
    with pytest.raises(ValueError, match="disabled"):
        ops.run("rollback")


@pytest.mark.parametrize("stage", ["before", "password"])
@pytest.mark.parametrize("action", ["boot", "switch", "rollback"])
def test_missing_efi_blocks_system_writes(
    repo: Path, system: Path, monkeypatch: pytest.MonkeyPatch, action: str, stage: str
) -> None:
    session = installed(repo)
    calls = []
    mounted = {"/boot"} if stage == "password" else set()
    monkeypatch.setattr(generations.os.path, "ismount", mounted.__contains__)

    def authenticate():
        calls.append("auth")
        mounted.clear()

    def command(argv: list[str], cwd: Path) -> None:
        calls.append(argv[0])
        if argv[0] != "sudo":
            (cwd / "result").symlink_to(system)

    ops = Operations(session, authenticate)
    monkeypatch.setattr(ops, "command", command)
    with pytest.raises(ValueError, match="EFI"):
        ops.run(action)
    assert "sudo" not in calls
    assert ("auth" in calls) == (stage == "password")
    assert session.profile.resolve() == session.running_target


def test_push_target_cannot_silently_change(
    session: Session, remote: Path, tmp_path: Path
) -> None:
    other = tmp_path / "second.git"
    git(tmp_path, "clone", "--bare", str(remote), str(other))
    origin = git(remote, "rev-parse", "main")
    git(session.repo, "remote", "set-url", "--push", "origin", str(other))
    vcs = Git(session)
    session.edit({"desktop.gaps": 5})
    session.save()
    commit = vcs.commit(vcs.review(session.raw), "Adjust gaps")
    with pytest.raises(ValueError, match="destination"):
        vcs.push(commit)
    assert git(other, "rev-parse", "main") == git(remote, "rev-parse", "main") == origin
    assert vcs.pending.read_text() == commit


def test_cancel_auth_and_recheck_after_prompt(
    session: Session, system: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def authenticate() -> None:
        raise ValueError("Authentication cancelled")

    ops = Operations(session, authenticate)

    def build(argv: list[str], cwd: Path) -> None:
        assert argv[0] != "sudo"
        (cwd / "result").symlink_to(system)

    monkeypatch.setattr(ops, "command", build)
    with pytest.raises(ValueError, match="cancelled"):
        ops.run("switch")
    assert ops.log and "cancelled" in ops.log.read_text() and not ops.verified
    ops.authenticate = lambda: session.repo.chmod(0o777)
    with pytest.raises(ValueError, match="writable"):
        ops.run("boot")
    assert not ops.verified


def test_interrupted_child_retains_output(session: Session, tmp_path: Path) -> None:
    ops = Operations(session, lambda: pytest.fail("unexpected sudo"))
    ops.log = tmp_path / "interrupted.log"
    with pytest.raises(ValueError, match="signal"):
        ops.command(["sh", "-c", "echo running; kill -TERM $$"], tmp_path)
    assert "running" in ops.log.read_text()


def test_git_branch_and_external_work(session: Session, remote: Path) -> None:
    repo = session.repo
    (repo / "new-file").write_text("private\n")
    (repo / "settings/schema.json").touch()
    vcs = Git(session)
    session.edit({"desktop.gaps": 4})
    session.save()
    git(repo, "checkout", "--detach", "-q")
    with pytest.raises(ValueError, match="main"):
        vcs.review(session.raw)
    assert (repo / "new-file").read_text() == "private\n"


def installed(repo: Path) -> Session:
    running = repo.parent / "running"
    profile = repo.parent / "profile"
    active = running / "etc/framework/settings.json"
    active.parent.mkdir(parents=True, exist_ok=True)
    active.write_text('{"version":1,"values":{}}')
    profile.symlink_to(running)
    return Session(repo, active=active, profile=profile)


def test_decision_survives_reopen_and_reverting_a_queued_change(repo: Path) -> None:
    from framework_settings.plan import plan

    s = installed(repo)
    assert plan(s).action == "none"
    s.edit({"neovim.column": 96})
    assert plan(s).action == "switch"
    assert plan(s, embedded=True).action == "boot"
    s.edit({"bootloader.theme": "minegrub"})
    s.save()
    s = Session(repo, active=s.active_path, profile=s.profile)
    decision = plan(s)
    assert decision.action == "boot" and len(decision.keys) == 2
    assert "Minimal GRUB Theme  →  Minegrub" in decision.summary(s)
    future = repo.parent / "future/etc/framework/settings.json"
    future.parent.mkdir(parents=True)
    future.write_bytes(s.raw)
    s.profile.unlink()
    s.profile.symlink_to(future.parents[2])
    s.refresh_active()
    assert plan(s).action == "none" and "next boot" in plan(s).effect
    s.edit({"bootloader.theme": "minimal"})
    assert plan(s).action == "boot" and "Replaces next boot" in plan(s).summary(s)


def test_partial_switch_requires_verified_retry(
    repo: Path, system: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from framework_settings.plan import plan

    current = repo.parent / "original"
    current.mkdir()
    operations.CURRENT.symlink_to(current)
    s = installed(repo)
    s.edit({"neovim.column": 91})
    ops = Operations(s, lambda: None)
    fail = True

    def command(argv: list[str], cwd: Path) -> None:
        if argv[0] != "sudo":
            (system / "etc/framework/settings.json").write_bytes(s.raw)
            (cwd / "result").symlink_to(system)
            return
        for link in (operations.CURRENT, operations.PROFILE):
            link.unlink()
            link.symlink_to(system)
        if fail:
            raise ValueError("late activation error")

    monkeypatch.setattr(ops, "command", command)
    with pytest.raises(ValueError, match="partial"):
        ops.run("switch")
    assert s.values == s.saved and not ops.verified
    reopened = Session(repo, active=s.active_path, profile=s.profile)
    assert reopened.active == reopened.saved
    assert reopened.last_phase == "failed" and plan(reopened).action == "switch"
    assert reopened.receipt.stat().st_mode & 0o777 == 0o600
    fail = False
    s.refresh_active()
    ops.run("switch")
    s.refresh_active()
    assert not s.unverified and plan(s).action == "none"


@pytest.mark.parametrize("stage", ["review", "authentication"])
def test_rollback_rejects_changed_profile(
    repo: Path, system: Path, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    s = installed(repo)
    generation = repo.parent / "profile-2-link"
    generation.symlink_to(s.running_target)
    s.profile.unlink()
    s.profile.symlink_to(generation.name)
    s.refresh_active()

    def replace_generation() -> None:
        # A profile can keep its link name but point to a different system.
        generation.unlink()
        generation.symlink_to(system)

    if stage == "review":
        replace_generation()

    def authenticate() -> None:
        assert stage == "authentication"
        replace_generation()

    ops = Operations(s, authenticate)
    monkeypatch.setattr(ops, "command", lambda *_: pytest.fail("Unexpected rollback"))
    with pytest.raises(ValueError, match="profile changed"):
        ops.run("rollback")


def test_reject_profile_change_while_authenticating(
    repo: Path, system: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = installed(repo)

    def authenticate() -> None:
        s.profile.unlink()
        s.profile.symlink_to(system)

    def command(argv: list[str], cwd: Path) -> None:
        assert argv[0] != "sudo"
        (cwd / "result").symlink_to(system)

    ops = Operations(s, authenticate)
    monkeypatch.setattr(ops, "command", command)
    with pytest.raises(ValueError, match="profile changed"):
        ops.run("boot")
    assert not ops.verified


@pytest.mark.asyncio
@pytest.mark.parametrize("theme", [True, False])
async def test_apply_ui_and_git_are_independent(
    repo: Path, system: Path, remote: Path, monkeypatch: pytest.MonkeyPatch, theme: bool
) -> None:
    from framework_settings.dialogs import Review
    from framework_settings.ui import Settings

    active = repo.parent / "original"
    active.mkdir()
    operations.CURRENT.symlink_to(active)
    s = installed(repo)
    ui = Settings(s, "bootloader" if theme else "neovim")
    calls = []
    initial = git(repo, "rev-parse", "HEAD")
    failure = True

    def fake(argv: list[str], cwd: Path) -> None:
        calls.append(argv[0])
        if argv[0] == "sudo":
            assert argv[4] == ("boot" if theme else "switch")
            operations.PROFILE.unlink()
            operations.PROFILE.symlink_to(system)
            if not theme:
                operations.CURRENT.unlink()
                operations.CURRENT.symlink_to(system)
        elif failure:
            raise ValueError("simulated rebuild failure")
        else:
            (system / "etc/framework/settings.json").write_bytes(s.raw)
            (cwd / "result").symlink_to(system)

    monkeypatch.setattr(ui.ops, "command", fake)
    monkeypatch.setattr(ui.ops, "authenticate", lambda: calls.append("auth"))
    async with ui.run_test(size=(122, 34)) as pilot:

        async def wait_review(confirm):
            async with asyncio.timeout(6):
                while not isinstance(ui.screen, Review) or ui.screen.confirm != confirm:
                    await pilot.pause(0.04)
            await pilot.pause()

        if theme:
            await pilot.press("enter", "j", "enter")
        else:
            await pilot.press("space")
        await pilot.press("f2")
        assert isinstance(ui.screen, Review)
        assert ("Next boot" if theme else "Apply now") in ui.screen.heading
        assert ui.focused.id == "cancel"
        await pilot.press("enter")
        assert not calls and s.saved != s.values
        await pilot.press("f2")
        await pilot.click("#secondary")
        await ui.workers.wait_for_complete()
        assert s.values == s.saved and not calls
        await pilot.press("f2")
        await pilot.click("#confirm")
        await wait_review("View log")
        assert (
            isinstance(ui.screen, Review)
            and "simulated rebuild failure" in ui.screen.body
        )
        assert calls == ["nixos-rebuild"] and not ui.ops.verified and s.unverified
        await pilot.click("#confirm")
        await pilot.pause()
        assert "FAILED" in ui.screen.body
        failure = False
        await pilot.press("escape", "f2")
        await pilot.click("#confirm")
        await wait_review("Review Git diff")
        assert calls == ["nixos-rebuild", "nixos-rebuild", "auth", "sudo"]
        assert isinstance(ui.screen, Review) and "successfully" in ui.screen.heading
        assert ui.screen.confirm == "Review Git diff"
        assert s.saved == (s.scheduled if theme else s.active)
        assert not s.unverified and git(repo, "rev-parse", "HEAD") == initial
        await pilot.click("#confirm")
        await wait_review("Commit")
        assert ui.screen.confirm == "Commit"
        await pilot.click("#confirm")
        await wait_review("Push")
        assert ui.screen.confirm == "Push"
        assert git(repo, "rev-parse", "HEAD") != initial
        assert git(remote, "rev-parse", "main") == initial
        await pilot.press("escape")
        assert ui.git.pending.exists() and not s.unverified


@pytest.mark.parametrize("event", ["channel", "after-build", "during-auth", "sync"])
def test_changed_release_never_reaches_root(session, system, monkeypatch, event):
    pin = session.repo / "nixpkgs-channel"
    changed = "https://releases.nixos.org/nixos/26.11/nixos-26.11.1111.111111111111\n"
    if event == "channel":
        release = system / "etc/framework/release"
        release.write_text(
            release.read_text().splitlines()[0] + "\n26.11.1111.111111111111\n"
        )

    def auth():
        if event not in ("sync", "during-auth"):
            pytest.fail("Asked for authentication for an unverified build")
        pin.write_text(changed)

    ops = Operations(session, auth)

    def command(argv, cwd):
        assert argv[0] != "sudo"
        (cwd / "result").symlink_to(system)
        if event == "after-build":
            pin.write_text(changed)

    monkeypatch.setattr(ops, "command", command)
    with pytest.raises(ValueError, match="pin|Nixpkgs"):
        ops.run("update" if event == "sync" else "boot")
    assert not ops.verified


@pytest.mark.asyncio
async def test_sync_applies_only_the_displayed_pin(session, system, monkeypatch):
    from unittest.mock import AsyncMock, Mock

    from framework_settings.deployment import Deployment

    async def review(title, body, *args, **kwargs):
        pin = session.repo / "nixpkgs-channel"
        if title == "Sync pinned Nixpkgs channel":
            assert pin.read_text().strip() in body
            pin.write_text(
                "https://releases.nixos.org/nixos/26.11/nixos-26.11.1111.111111111111\n"
            )
            return "yes"
        return None

    view = Mock()
    view.review = AsyncMock(side_effect=review)
    view.start_progress = AsyncMock(return_value=Mock())
    deployment = Deployment(
        view, session, False, lambda: pytest.fail("Unexpected sudo")
    )
    monkeypatch.setattr(
        deployment.ops, "command", lambda *args: pytest.fail("unexpected write")
    )
    await deployment.operation("update")
    assert "pin changed during review" in view.review.call_args.args[1]
