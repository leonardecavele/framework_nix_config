import json
import sys

import pytest
from framework_settings import cli
from framework_settings import session as live
from framework_settings.daily import Daily, Panel
from framework_settings.dialogs import Review
from framework_settings.ui import Settings


@pytest.mark.asyncio
async def test_daily_without_clone(monkeypatch, tmp_path):
    monkeypatch.setenv("FRAMEWORK_SETTINGS_REPO", str(tmp_path))
    monkeypatch.setattr(live, "snapshot", lambda: {"audio": "42%"})
    app = Daily(readonly=True)
    async with app.run_test(size=(65, 18)) as pilot:
        await pilot.press("l")
        await pilot.pause()
        assert app.panel.page == "quick"
        await pilot.resize_terminal(47, 12)
        await pilot.click("#controls", offset=(2, 0))
        await pilot.pause()
        assert isinstance(app.screen, Review)
        await pilot.press("escape", "escape")
        assert app.panel.page == "home"
        await pilot.press("escape")


@pytest.mark.asyncio
async def test_return_preserves_draft(session, monkeypatch):
    session.edit({"desktop.gaps": 7})
    monkeypatch.setattr(live, "snapshot", dict)
    app = Settings(session, "desktop")
    async with app.run_test() as pilot:
        await pilot.press("f1")
        await pilot.pause()
        assert isinstance(app.screen, Panel)
        await pilot.press("escape")
        await pilot.pause()
        assert app.section == "desktop" and session.values["desktop.gaps"] == 7


def test_quick_audio_keeps_mute_and_reports_missing_devices(monkeypatch):
    replies = iter(["Volume: 0.44", "Volume: 1.05 [MUTED]", "", "Unavailable"])
    monkeypatch.setattr(live, "query", lambda *args: next(replies))
    assert live.volume("sink") == "44%"
    assert live.volume("source") == "105% [MUTED]"
    assert live.volume("sink") == "Unavailable"
    assert live.volume("source") == "Unavailable"


def test_controls_do_not_edit_git(repo, monkeypatch):
    actions = []
    monkeypatch.setattr(Panel, "native", lambda self, *args: actions.append(args))

    async def simulate():
        panel = Panel("quick")
        await panel.perform("network")
        await panel.perform("audio")

    import asyncio

    asyncio.run(simulate())
    assert actions == [("nmtui",), ("wiremix", "--tab", "output", "--mouse")]
    assert not json.loads((repo / "settings/preferences.json").read_bytes())["values"]


def test_legacy_and_new(repo, monkeypatch):
    apps = []
    monkeypatch.setattr(Settings, "run", lambda self: apps.append(self))
    for arg in ([], ["--config"]):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "test",
                *arg,
                "--repo",
                str(repo),
                "--section",
                "keybindings",
                "--app",
                "sway",
                "--read-only",
                "--embedded",
            ],
        )
        cli.main()
        assert (
            apps[-1].app_filter == "sway"
            and apps[-1].s.readonly
            and apps[-1].ops.embedded
        )


def test_custom_shortcut_precedes_new_default(session):
    vals = session.schema.load(
        b'{"version":1,"values":{"keybindings.sway.browser":["Super+i"]}}'
    )
    assert vals["keybindings.sway.quick"] == []
    assert vals["keybindings.sway.browser"] == ["Super+i"]
    session.schema.validate(vals)


def test_repeated_toggles_preserve_one_window(monkeypatch, tmp_path):
    import fcntl

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    actions = []
    node = {"id": 13, "app_id": "framework-floating", "visible": True, "focused": True}

    def sway(*args):
        if args[-1] == "get_tree":
            return json.dumps({"nodes": [{"floating_nodes": [node]}]})
        actions.append(args[-1])
        return ""

    monkeypatch.setattr(live, "run", sway)
    monkeypatch.setattr(live, "detached", lambda *args: pytest.fail("Duplicate Kitty"))
    live.toggle(["floating"])
    node.update(visible=False, focused=False)
    live.toggle(["floating"])
    with (tmp_path / "framework-floating").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        live.toggle(["floating"])
    assert actions == [
        "[con_id=13] move scratchpad",
        "[con_id=13] move container to workspace current, focus",
    ]


def test_floating_start_keeps_lock_during_transient_ipc_failure(monkeypatch, tmp_path):
    from unittest.mock import Mock

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setattr(live.time, "sleep", lambda _: None)
    lookup = Mock(
        side_effect=[
            "{}",
            RuntimeError("swaymsg unavailable or timed out"),
            '{"app_id":"framework-floating"}',
        ]
    )
    child = Mock()
    child.poll.side_effect = [None, None, 0]
    launch = Mock(return_value=child)
    monkeypatch.setattr(live, "detached", launch)
    monkeypatch.setattr(live, "run", lookup)
    live.toggle(["floating"])
    launch.assert_called_once()
    assert lookup.call_count == 3


def test_system_snapshot_can_be_linked_but_local_state_cannot(repo):
    from framework_settings.local import Local, active

    store = repo / "snapshot"
    store.write_text('{"values":{"editors.default":"Neovim"}}')
    system = repo / "settings.json"
    system.symlink_to(store)
    assert active(system)["editors.default"] == "Neovim"
    state = Local("projects")
    state.path.parent.mkdir(parents=True)
    state.path.symlink_to(store)
    with pytest.raises(ValueError, match="regular file"):
        Local("projects")


def usb_disk(seq=903, mount=None):
    return {
        "type": "disk",
        "path": "/dev/sdb",
        "tran": "usb",
        "rm": True,
        "fstype": None,
        "mountpoints": [],
        "disk-seq": seq,
        "children": [
            {
                "type": "part",
                "path": "/dev/sdb1",
                "fstype": "ext4",
                "mountpoints": [mount],
            }
        ],
    }


def test_usb_choices_inspect_all_partitions_and_skip_system_mounts(monkeypatch):
    disk = usb_disk(mount="/run/media/me/Data")

    def snapshot(*args):
        # Without --tree, PATH alone leaves the partition outside its parent.
        devices = [disk]
        if "--tree" not in args:
            devices = [dict(disk, children=[]), *disk["children"]]
        return json.dumps({"blockdevices": devices})

    monkeypatch.setattr(live, "run", snapshot)
    assert list(live.removable().values()) == ["Unmount   /dev/sdb1   ext4"]
    disk["children"].append(usb_disk(mount="/boot")["children"][0])
    assert not live.removable()
    disk["children"] = [dict(usb_disk()["children"][0], type="crypt")]
    assert not live.removable()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "after", [[usb_disk()], [], [usb_disk(seq=904)], [usb_disk(mount="/")]]
)
async def test_usb_confirmation_rechecks_device_identity(monkeypatch, after):
    from unittest.mock import AsyncMock

    snapshots = iter([[usb_disk()], after])
    actions = []

    def run(*args, **kwargs):
        if args[0] == "lsblk":
            return json.dumps({"blockdevices": next(snapshots)})
        actions.append(args)
        return "Done"

    monkeypatch.setattr(live, "run", run)
    panel = Panel("quick")
    panel.choose = AsyncMock(side_effect=lambda _, items: next(iter(items)))
    panel.review = AsyncMock(return_value="yes")
    if after == [usb_disk()]:
        await panel.perform("usb")
        assert actions == [("udisksctl", "mount", "-b", "/dev/sdb1")]
    else:
        with pytest.raises(ValueError, match="Drive list changed"):
            await panel.perform("usb")
        assert not actions
