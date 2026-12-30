import asyncio
from unittest.mock import AsyncMock, Mock

import pytest
from framework_settings import displays, hardware


def test_threshold_hysteresis(session):
    previous = 0
    alerts = []
    for level in (25, 20, 19, 21, 19, 10, 9, 13, 10):
        value = hardware.alert(level, "Discharging", [20, 10], previous)
        if value and value != previous:
            alerts.append(value)
        previous = value
    assert alerts == [20, 10]
    assert hardware.alert(90, "Charging", [20, 10], previous) == 0
    assert hardware.alert(8, "Discharging", [20, 10], 0) == 10
    with pytest.raises(ValueError):
        session.schema.validate(session.values | {"desktop.batteryCritical": 22})


def test_zram_is_not_resume(monkeypatch):
    values = {
        "state": "freeze mem disk",
        "resume": "253:1",
        "swaps": "Filename Type Size Used Priority\n/dev/zram0 partition 200 0 0",
    }
    monkeypatch.setattr(hardware, "read", lambda path: values.get(path.name, "Unknown"))
    monkeypatch.setattr(hardware, "query", lambda *argv: 's "yes"')
    body, actions = hardware.sleep_info()
    assert "zram alone" in body and not actions


def layout():
    return {
        "eDP-1": {
            "on": True,
            "mode": "1920x1080@60.000Hz",
            "x": 0,
            "y": 0,
            "scale": 1.5,
        },
        "HDMI-A-1": {"on": False},
    }


def test_no_blind_preview(monkeypatch, repo):
    calls = []
    monkeypatch.setattr(displays, "run", lambda *args: calls.append(args))
    plan = layout()
    displays.apply(plan)
    assert "enable mode" in calls[0][-1] and "disable" in calls[1][-1]
    assert b"position 0,0 scale 1.5" in displays.config({"test": plan})
    with pytest.raises(ValueError):
        displays.apply({"HDMI-A-1": {"on": False}})
    with pytest.raises(ValueError):
        displays.command("DP-1; exec x", plan["eDP-1"])
    monkeypatch.setattr(displays, "query", lambda *args: "inactive")
    with pytest.raises(ValueError, match="expired"):
        displays.keep(plan, "1" * 32)
    monkeypatch.setattr(displays, "connected", list)
    with pytest.raises(ValueError):
        displays.preview(plan, plan)


def test_rollback_precedes_mode_change(monkeypatch, repo):
    events = []
    before = layout()
    monkeypatch.setattr(displays, "current", lambda outputs: before)
    monkeypatch.setattr(displays, "connected", lambda: [{"name": "new"}])
    monkeypatch.setattr(
        displays,
        "query",
        lambda *argv: (
            "SubState=waiting\nInvocationID=" + "1" * 32
            if "show" in argv
            else "inactive"
        ),
    )
    monkeypatch.setattr(displays, "run", lambda *argv: events.append(argv))
    displays.preview(before, before)
    assert events[0][0] == "systemd-run" and events[-1][0] == "swaymsg"
    displays.restore()
    assert events[-1][-1] == "output * enable"


@pytest.mark.parametrize("confirm", [None, "yes"])
@pytest.mark.parametrize("stale", [False, True])
def test_display_dialog_controls_only_its_own_preview(
    monkeypatch, repo, confirm, stale
):
    outputs = [{"name": name, "modes": []} for name in layout()]
    monkeypatch.setattr(displays, "connected", lambda: outputs)
    monkeypatch.setattr(displays, "current", lambda _: layout())
    timer = ""
    calls = []

    def command(*args):
        nonlocal timer
        if args[0] == "systemd-run":
            timer = "1" * 32
        if "show" in args:
            return f"SubState=waiting\nInvocationID={timer}"
        if "is-active" in args:
            return "active" if timer else "inactive"
        calls.append(args)
        return ""

    async def review(*args):
        nonlocal timer
        assert timer
        if stale:
            timer = "2" * 32
        calls.clear()
        return confirm

    monkeypatch.setattr(displays, "query", command)
    monkeypatch.setattr(displays, "run", command)
    panel = Mock(choose=AsyncMock(side_effect=["custom", "apply"]), review=review)
    if stale and confirm:
        with pytest.raises(ValueError, match="expired"):
            asyncio.run(displays.configure(panel))
    else:
        asyncio.run(displays.configure(panel))
    state = displays.Local("displays")
    if stale:
        assert not calls and not state.path.exists()
    else:
        assert ("systemctl", "--user", "stop", displays.UNIT + ".timer") in calls
        if confirm:
            assert state.data["HDMI-A-1 eDP-1"] == layout()
            assert (state.path.parent / "kanshi.conf").read_bytes() == displays.config(
                state.data
            )
        else:
            assert not state.path.exists() and any(
                args[0] == "swaymsg" for args in calls
            )


def test_display_failure_preserves_a_concurrent_profile_edit(monkeypatch, repo):
    profile = displays.Local("displays").path.parent / "kanshi.conf"
    monkeypatch.setattr(displays, "connected", lambda: [{"name": n} for n in layout()])
    monkeypatch.setattr(displays, "current", lambda _: layout())
    monkeypatch.setattr(displays, "timer_id", lambda: "1" * 32)

    def fail(*args):
        profile.write_bytes(b"edited externally")
        raise RuntimeError("restart failed")

    monkeypatch.setattr(displays, "run", fail)
    with pytest.raises(ValueError, match="changed externally"):
        displays.keep(layout(), "1" * 32)
    assert profile.read_bytes() == b"edited externally"
    assert not displays.Local("displays").path.exists()


@pytest.mark.parametrize("change", ["scale", "mode", "position", "enabled", "none"])
def test_keep_requires_the_previewed_layout(monkeypatch, repo, change):
    active = {
        "name": "eDP-1",
        "active": True,
        "scale": 1.5,
        "current_mode": {"width": 1920, "height": 1080, "refresh": 60000},
        "rect": {"x": 0, "y": 0},
    }
    # Sway 1.12 omits scale and current_mode for a disabled connector.
    other = {"name": "HDMI-A-1", "active": False, "rect": {"x": 0, "y": 0}}
    outputs = [active, other]
    monkeypatch.setattr(displays, "connected", lambda: outputs)
    if change == "scale":
        active["scale"] = 1
    elif change == "mode":
        active["current_mode"]["refresh"] = 59940
    elif change == "position":
        active["rect"]["x"] = 100
    elif change == "enabled":
        outputs[1] = active | {"name": "HDMI-A-1"}
    else:
        assert displays.current(outputs)["HDMI-A-1"]["scale"] == 1
    token = "1" * 32
    monkeypatch.setattr(displays, "timer_id", lambda: token)
    command = Mock()
    monkeypatch.setattr(displays, "run", command)
    if change == "none":
        displays.keep(layout(), token)
        assert displays.Local("displays").data["HDMI-A-1 eDP-1"] == layout()
    else:
        with pytest.raises(ValueError, match="changed"):
            displays.keep(layout(), token)
        command.assert_not_called()
        state = displays.Local("displays")
        assert (
            not state.path.exists() and not (state.path.parent / "kanshi.conf").exists()
        )


def test_malformed_display_rollback_restores_visible_output(monkeypatch, repo):
    displays.Local("display-rollback").save({"eDP-1": None})
    monkeypatch.setattr(displays, "connected", lambda: [{"name": "eDP-1"}])
    run = Mock()
    query = Mock()
    monkeypatch.setattr(displays, "run", run)
    monkeypatch.setattr(displays, "query", query)
    displays.restore()
    run.assert_called_once_with("swaymsg", "-q", "output * enable")
    query.assert_called_once_with("systemctl", "--user", "start", "kanshi.service")


@pytest.mark.parametrize("action", ["hibernate", "suspend-then-hibernate"])
def test_sleep_menu_rechecks_inhibitors_after_confirmation(monkeypatch, action):
    panel = AsyncMock()
    panel.choose.return_value = action
    panel.review.return_value = "yes"
    monkeypatch.setattr(hardware, "sleep_info", lambda: ("", {action: action}))
    monkeypatch.setattr(hardware, "unavailable_power", lambda: {action: "blocked"})
    run = Mock()
    monkeypatch.setattr(hardware, "run", run)
    with pytest.raises(ValueError, match="available"):
        asyncio.run(hardware.handle(panel, "sleep", False))
    run.assert_not_called()
