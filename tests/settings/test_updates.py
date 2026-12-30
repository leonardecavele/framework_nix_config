"""Real checkout, profile links and receipts. No network, root or host activation."""

import hashlib
import json
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest
from framework_settings import candidate, generations, operations, release, updates
from framework_settings.deployment import Deployment
from framework_settings.operations import Operations, exclusive
from framework_settings.storage import Session
from framework_settings.update_view import primary
from framework_settings.updates import UpdateManager

CURRENT = "26.11.2320.ff8c1669a92f"
NEXT = "26.11.3810.c0e0185d28c3"


@pytest.mark.parametrize(
    "redirect",
    [
        "http://releases.nixos.org/nixos/26.11/nixos-" + NEXT,
        "https://releases.nixos.org.invalid/nixos/26.11/nixos-" + NEXT,
        release.url("27.05.5000.aaaaaaaaaaaa"),
        release.url("26.11.2319.aaaaaaaaaaaa"),
        release.url("26.11.2320.aaaaaaaaaaaa"),
        release.url(NEXT) + "?token=bad",
        release.url(NEXT).replace("/26.11/", "/27.05/"),
    ],
)
def test_untrusted_or_non_forward_redirect(monkeypatch, redirect):
    monkeypatch.setattr(release, "run", lambda *args, **kw: redirect + release.ARCHIVE)
    with pytest.raises(ValueError):
        release.latest(CURRENT)


def system(path, repo, version):
    data = path / "etc/framework"
    data.mkdir(parents=True)
    (data / "settings.json").write_bytes(
        (repo / "settings/preferences.json").read_bytes()
    )
    (data / "repository").write_text(str(repo))
    (data / "esp").write_text("/boot")
    (data / "release").write_text(f"{version}\n{version}\n")
    (data / "components.json").write_text(
        json.dumps({"Kernel": "6.18" if version == CURRENT else "6.19"})
    )
    digest = hashlib.sha256((repo / "configuration.nix").read_bytes()).hexdigest()
    (data / "update-inputs.json").write_text(json.dumps({"configuration.nix": digest}))
    (path / "bin").mkdir()
    (path / "bin/switch-to-configuration").touch()


@pytest.fixture
def lab(repo, tmp_path, monkeypatch):
    (repo / release.PIN_FILE).write_text(release.url(CURRENT) + "\n")
    for args in (
        ["init", "-b", "main"],
        ["add", "."],
        [
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-m",
            "Fixture",
        ],
    ):
        subprocess.run(["git", *args], cwd=repo, capture_output=True, check=True)
    store = tmp_path / "store"
    active, result, profile = store / "active", store / "new", tmp_path / "system"
    system(active, repo, CURRENT)
    system(result, repo, NEXT)
    profile.symlink_to(active)
    s = Session(repo, active=active / "etc/framework/settings.json", profile=profile)
    calls = []
    ops = Operations(s, lambda: calls.append(["auth"]))
    manager = UpdateManager(ops)

    def simulate(argv, cwd):
        assert argv[:3] == ["sudo", "-n", "--"]
        calls.append(argv)
        if argv[3] == "nixos-rebuild":
            assert argv[4:] == ["boot", "--store-path", str(result)]
            profile.unlink()
            profile.symlink_to(result)

    run = subprocess.run

    def execute(argv, **kwargs):
        if argv[0] == "git":
            return run(argv, **kwargs)
        calls.append(argv)
        if argv[0] == "curl":
            assert (
                argv[1] == "-q"
                and argv[-1] == "https://channels.nixos.org/nixos-26.11/nixexprs.tar.xz"
            )
            return subprocess.CompletedProcess(
                argv, 0, release.url(NEXT) + release.ARCHIVE
            )
        assert argv[0] == "nix-build"
        assert "nixpkgs=" + release.url(NEXT) + release.ARCHIVE in argv
        assert "nixos-config=" + str(repo / "configuration.nix") in argv
        link = Path(argv[argv.index("--out-link") + 1])
        link.unlink(missing_ok=True)
        link.symlink_to(result)
        return subprocess.CompletedProcess(argv, 0, str(result).encode() + b"\n")

    monkeypatch.setattr(operations, "STORE", store)
    monkeypatch.setattr(operations, "PROFILE", profile)
    monkeypatch.setattr(operations, "ENTRY", tmp_path / "absent")
    monkeypatch.setattr(generations.os.path, "ismount", lambda path: path == "/boot")
    monkeypatch.setattr(generations, "ESP", active / "etc/framework/esp")
    monkeypatch.setattr(updates, "INSTALLED_REPO", active / "etc/framework/repository")
    monkeypatch.setattr(ops, "command", simulate)
    monkeypatch.setattr(subprocess, "run", execute)
    monkeypatch.setattr(
        candidate.shutil, "disk_usage", lambda path: Mock(free=10 * 2**30)
    )
    monkeypatch.setattr(
        candidate, "check", lambda ops, path: calls.append(["test", path])
    )
    return manager, calls, result


def test_clean_checkout_must_still_match_deployed_files(lab, tmp_path):
    manager, calls, _ = lab
    s = manager.s
    hardware = tmp_path / "host.nix"
    hardware.write_text("{}")
    (s.repo / "hardware-configuration.nix").symlink_to(hardware)
    palette = "settings/palettes/interface.json"
    manifest = s.running_target / "etc/framework/update-inputs.json"
    manifest.write_text(
        json.dumps(
            {
                path: hashlib.sha256((s.repo / path).read_bytes()).hexdigest()
                for path in ("hardware-configuration.nix", palette)
            }
        )
    )

    def git(*args):
        return subprocess.check_output(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                *args,
            ],
            cwd=s.repo,
        )

    git("add", "hardware-configuration.nix")
    git("commit", "-m", "Link the machine configuration")
    assert candidate.inputs(manager.ops)
    with (s.repo / palette).open("a") as out:
        out.write("\n")
    git("commit", "-am", "Change a deployed palette")
    assert not git("status", "--porcelain")
    report = manager.prepare()
    assert not report.ready and palette in report.message and not calls


def test_review_and_install_exact_build(lab):
    manager, calls, result = lab
    pin = manager.s.repo / release.PIN_FILE
    old = pin.read_bytes()
    ready = manager.prepare()
    assert manager.status() == ready and ready.ready
    assert "6.18 → 6.19" in ready.details
    assert [cmd[0] for cmd in calls] == ["curl", "nix-build", "test"]
    assert pin.read_bytes() == old
    assert manager.receipt.stat().st_mode & 0o777 == 0o600
    assert manager.s.profile.resolve() != result
    pending = manager.install(ready)
    assert manager.status() == pending and pending.state == "pending"
    assert manager.s.profile.resolve() == result != manager.s.running_target
    assert pin.read_text() == release.url(NEXT) + "\n"
    assert [cmd[0] for cmd in calls[3:]] == [
        "nix-build",
        "test",
        "auth",
        "sudo",
        "sudo",
        "sudo",
    ]
    assert calls[-2][3:] == ["nix-channel", "--add", release.url(NEXT), "nixos"]
    assert calls[-1][3:] == ["nix-channel", "--update", "nixos"]
    assert manager.s.receipt.read_text().endswith("boot verified")
    manager.s.active_path = result / "etc/framework/settings.json"
    manager.s.refresh_active()
    assert manager.status().state == "current" and manager.status().current == NEXT


@pytest.mark.parametrize(
    "event",
    [
        "draft",
        "edited",
        "pin",
        "disk",
        "channel",
        "build",
        "test",
        "profile",
        "current",
    ],
)
def test_failed_or_unnecessary_preparation_never_installs(lab, monkeypatch, event):
    manager, calls, result = lab
    s = manager.s
    pin = s.repo / release.PIN_FILE
    if event == "draft":
        s.edit({"desktop.gaps": 7})
    elif event == "edited":
        (s.repo / "configuration.nix").write_text("unreviewed")
    elif event == "pin":
        pin.write_text(release.url(NEXT) + "\n")
    elif event == "disk":
        monkeypatch.setattr(shutil, "disk_usage", lambda path: Mock(free=8))
    elif event == "channel":
        monkeypatch.setattr(release, "run", Mock(side_effect=RuntimeError("Offline")))
    elif event == "build":
        (result / "etc/framework/release").write_text(f"{CURRENT}\n{NEXT}\n")
    elif event == "test":
        monkeypatch.setattr(
            candidate, "check", Mock(side_effect=ValueError("Neovim failed"))
        )
    elif event == "profile":
        s.profile.unlink()
        s.profile.symlink_to(result)
    else:
        monkeypatch.setattr(release, "latest", lambda value: value)
    before = pin.read_bytes(), s.profile.resolve()
    status = manager.prepare()
    assert status.state in (
        ("current",) if event == "current" else ("blocked", "failed")
    )
    assert not status.ready and (pin.read_bytes(), s.profile.resolve()) == before
    assert all(cmd[0] not in ("sudo", "auth") for cmd in calls)
    if event not in ("build", "test"):
        assert not manager.link.exists()


@pytest.mark.parametrize(
    "event",
    ["timestamp", "lost", "receipt", "tamper", "auth", "embedded", "readonly", "race"],
)
def test_stale_review_cannot_authorize_sudo(lab, monkeypatch, event):
    m, calls, result = lab
    ready = m.prepare()
    if event == "timestamp":
        monkeypatch.setattr(
            updates.time, "time", lambda: ready.timestamp + updates.WEEK
        )
    elif event == "lost":
        m.link.unlink()
    elif event == "receipt":
        m.receipt.write_text("invalid")
    elif event == "tamper":
        # A forged local path and matching GC root still cannot select the sudo target.
        m.link.unlink()
        m.link.symlink_to(m.s.running_target)
        ready = m.save(replace(ready, result=str(m.s.running_target)))
    elif event == "auth":
        m.ops.authenticate = lambda: (m.s.repo / "configuration.nix").write_text(
            "changed"
        )
    elif event == "embedded":
        m.ops.embedded = True
    elif event == "readonly":
        m.s.readonly = True
    else:
        m.save(replace(ready, message="changed"))
    with pytest.raises(ValueError):
        m.install(ready)
    assert m.s.profile.resolve() != result and all(c[0] != "sudo" for c in calls)
    assert (m.s.repo / release.PIN_FILE).read_text().strip() == release.url(CURRENT)


def test_partial_failure_is_not_reported_as_success(lab):
    m, _calls, result = lab
    ready = m.prepare()
    m.ops.sync_channel = Mock(side_effect=ValueError("offline"))
    with pytest.raises(ValueError, match="Boot profile updated"):
        m.install(ready)
    m.s.refresh_active()
    assert m.s.profile.resolve() == result and m.status().state == "failed"
    assert "Sync pinned" in m.status().message
    assert not primary(m.status(), m.s, False)


@pytest.mark.parametrize("event", ["expired", "lost"])
def test_review_must_still_be_valid_after_password_prompt(lab, monkeypatch, event):
    manager, calls, _ = lab
    ready = manager.prepare()

    def authenticate():
        if event == "expired":
            monkeypatch.setattr(
                updates.time, "time", lambda: ready.timestamp + updates.WEEK
            )
        else:
            manager.link.unlink()

    manager.ops.authenticate = authenticate
    with pytest.raises(ValueError, match="changed"):
        manager.install(ready)
    assert all(cmd[0] != "sudo" for cmd in calls)
    assert manager.s.profile.resolve() == manager.s.running_target
    assert release.pinned(manager.s.repo) == CURRENT


@pytest.mark.parametrize("phase", ["activating", "failed"])
def test_open_update_page_observes_another_sessions_failed_switch(lab, phase):
    manager, calls, _ = lab
    ready = manager.prepare()
    session = manager.s
    other = Session(session.repo, active=session.active_path, profile=session.profile)
    # A late switch failure can leave both profile links unchanged.
    other.record_apply("switch", phase)
    with pytest.raises(ValueError):
        manager.install(ready)
    assert all(cmd[0] not in ("auth", "sudo") for cmd in calls)
    assert session.receipt.read_text().endswith("switch " + phase)
    status = manager.status()
    assert not status.ready and not primary(status, session, False)
    other.record_apply("switch", "verified")
    assert manager.status() == ready


def test_stopped_job_and_duplicate_requests(lab):
    m, calls, _ = lab
    with exclusive(m.s):
        m.save(updates.UpdateStatus("building", CURRENT, timestamp=1234))
        assert m.status().state == "building"
        with pytest.raises(ValueError, match="already"):
            m.prepare()
        with pytest.raises(ValueError, match="already"):
            m.ops.run("boot")
    assert not calls and m.status().state == "stale"


@pytest.mark.asyncio
async def test_cancel_before_authentication_and_private_report(lab):
    m, calls, _ = lab
    ready = m.prepare()
    view = Mock()
    view.review = AsyncMock(side_effect=[None, "yes", None])
    deployment = Deployment(view, m.s, False, Mock())
    await deployment.install_update(ready)
    assert m.status() == ready and len(calls) == 3
    view.start_progress.assert_not_called()
    await deployment.update_report()
    (report,) = m.s.state.glob("report-*.txt")
    assert report.stat().st_mode & 0o777 == 0o600
    assert NEXT in report.read_text() and str(m.s.repo) not in report.read_text()


def test_timer_defers_recent_success_but_not_manual_request(lab, monkeypatch):
    m, _, _ = lab
    ready = m.prepare()
    monkeypatch.setattr(updates, "Session", lambda path: m.s)
    monkeypatch.setattr(updates.os, "geteuid", lambda: 1000)
    prepare = Mock(return_value=ready)
    monkeypatch.setattr(UpdateManager, "prepare", prepare)
    from framework_settings import session

    monkeypatch.setattr(session, "query", Mock())
    updates.background(True)
    prepare.assert_not_called()
    updates.background(False)
    prepare.assert_called_once()


def test_missing_efi_mount_blocks_build(lab):
    manager, calls, _ = lab
    (manager.s.active_path.parent / "esp").write_text(str(manager.s.repo))
    assert "not mounted" in manager.prepare().message
    assert [cmd[0] for cmd in calls] == ["curl"]


def test_update_cannot_drop_nested_esp(lab, monkeypatch, tmp_path):
    manager, calls, result = lab
    generations.ESP.write_text("/boot/efi")
    monkeypatch.setattr(generations, "FSTAB", tmp_path / "fstab")
    generations.FSTAB.write_text("/dev/boot /boot ext4 defaults\n")
    monkeypatch.setattr(
        generations.os.path, "ismount", {"/boot", "/boot/efi"}.__contains__
    )
    assert (result / "etc/framework/esp").read_text() == "/boot"
    status = manager.prepare()
    assert status.state == "failed" and "EFI mount changed" in status.message
    assert [cmd[0] for cmd in calls] == ["curl", "nix-build"]
    assert manager.s.profile.resolve() == manager.s.running_target


@pytest.mark.parametrize("stage", ["prepare", "password"])
def test_missing_separate_boot_blocks_update(lab, monkeypatch, tmp_path, stage):
    manager, calls, result = lab
    for path in (manager.s.running_target, result):
        (path / "etc/framework/esp").write_text("/boot/efi")
    monkeypatch.setattr(generations, "FSTAB", tmp_path / "fstab")
    generations.FSTAB.write_text("/dev/boot /boot ext4 defaults\n")
    mounted = {"/boot/efi"}
    monkeypatch.setattr(generations.os.path, "ismount", mounted.__contains__)
    if stage == "prepare":
        status = manager.prepare()
        assert status.state == "failed" and "separate" in status.message
        assert [cmd[0] for cmd in calls] == ["curl"]
    else:
        mounted.add("/boot")
        reviewed = manager.prepare()
        assert reviewed.ready
        manager.ops.authenticate = lambda: mounted.remove("/boot")
        with pytest.raises(ValueError, match="separate"):
            manager.install(reviewed)
        assert all(cmd[0] != "sudo" for cmd in calls)
        assert manager.s.profile.resolve() == manager.s.running_target
        assert release.pinned(manager.s.repo) == CURRENT


def test_unrelated_next_boot_never_inherits_a_candidates_checks(lab, tmp_path):
    manager, calls, _ = lab
    ready = manager.prepare()
    assert ready.ready and ready.details
    other = tmp_path / "other"
    system(other, manager.s.repo, CURRENT)
    manager.s.profile.unlink()
    manager.s.profile.symlink_to(other)
    status = manager.status()
    assert status.state == "pending" and status.candidate == CURRENT
    assert not status.details and not status.source and not status.result
    assert not primary(status, manager.s, False)
    assert manager.read() == ready
    assert all(cmd[0] != "sudo" for cmd in calls)


def test_changed_profile_stops_stale_prepare_request(lab, monkeypatch):
    from framework_settings import session

    manager, _, result = lab
    manager.s.profile.unlink()
    manager.s.profile.symlink_to(result)
    request = Mock()
    monkeypatch.setattr(session, "run", request)
    with pytest.raises(ValueError, match="profile changed"):
        manager.request()
    request.assert_not_called()


def test_booting_an_older_generation_updates_the_running_release(lab, tmp_path):
    manager, _, result = lab
    pending = manager.install(manager.prepare())
    old = "26.11.1111.111111111111"
    fallback = tmp_path / "fallback"
    system(fallback, manager.s.repo, old)
    manager.s.active_path = fallback / "etc/framework/settings.json"
    manager.s.refresh_active()
    status = manager.status()
    assert status.state == "pending" and status.candidate == NEXT
    assert status.current == old and not status.details
    assert manager.read() == pending and manager.s.profile.resolve() == result


def test_git_publication_keeps_other_files_out_of_the_commit(lab, tmp_path):
    from framework_settings.vcs import Git

    manager, _, _ = lab
    git = Git(manager.s)
    remote = tmp_path / "origin.git"
    git.run("config", "user.name", "Test")
    git.run("config", "user.email", "test@example.invalid")
    git.run("clone", "--bare", ".", str(remote))
    git.run("remote", "add", "origin", str(remote))
    before = git.main()
    manager.install(manager.prepare())
    assert git.main() == before and not manager.link.exists()
    manager.s.refresh_active()
    (manager.s.repo / "private").write_text("never stage this automatically")
    git.run("add", "private")
    review = git.review_pin(NEXT)
    assert NEXT in review.diff and "private" not in review.diff
    head = git.commit(review, "Advance the release pin")
    assert git.text("diff", "--name-only", before, head) == release.PIN_FILE
    assert git.text("diff", "--cached", "--name-only") == "private"
    git.push(head)
    assert git.text("rev-parse", "origin/main") == head


def test_failure_releases_only_the_temporary_build_root(lab, monkeypatch):
    manager, _, result = lab
    monkeypatch.setattr(
        candidate, "check", Mock(side_effect=ValueError("Neovim failed"))
    )
    assert manager.prepare().state == "failed"
    assert not manager.link.is_symlink()
    assert result.is_dir() and manager.s.profile.resolve() == manager.s.running_target


def test_cancel_authentication_preserves_verified_candidate(lab):
    manager, _, result = lab
    reviewed = manager.prepare()
    manager.ops.authenticate = Mock(side_effect=ValueError("Authentication cancelled"))
    with pytest.raises(ValueError, match="cancelled"):
        manager.install(reviewed)
    assert manager.status() == reviewed
    assert manager.link.resolve() == result


def test_stale_pending_is_not_a_permanent_up_to_date_indicator(lab, monkeypatch):
    manager, _, result = lab
    pending = manager.install(manager.prepare())
    manager.s.active_path = result / "etc/framework/settings.json"
    manager.s.refresh_active()
    monkeypatch.setattr(updates.time, "time", lambda: pending.timestamp + updates.WEEK)
    assert manager.status().state == "stale"
