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


def test_no_blind_preview(monkeypatch):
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
        displays.keep(plan)
    monkeypatch.setattr(displays, "connected", list)
    with pytest.raises(ValueError):
        displays.preview(plan, plan)


def test_rollback_precedes_mode_change(monkeypatch, repo):
    events = []
    before = layout()
    monkeypatch.setattr(displays, "current", lambda outputs: before)
    monkeypatch.setattr(displays, "connected", lambda: [{"name": "new"}])
    monkeypatch.setattr(displays, "query", lambda *argv: "inactive")
    monkeypatch.setattr(displays, "run", lambda *argv: events.append(argv))
    displays.preview(before, before)
    assert events[0][0] == "systemd-run" and events[-1][0] == "swaymsg"
    displays.restore()
    assert events[-1][-1] == "output * enable"
