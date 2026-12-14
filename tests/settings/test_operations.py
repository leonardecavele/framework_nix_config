import subprocess
from pathlib import Path

import pytest
from framework_settings import operations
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
    (etc / "repository").write_text(str(session.repo))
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
