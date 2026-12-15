from pathlib import Path

import pytest
from framework_settings import generations as g


def fixture(root: Path, total: int = 20):
    store = root / "store"
    run = root / "run"
    run.mkdir()
    menu = root / "menu"
    profile = root / "system"
    lines = []
    for i in range(1, total + 1):
        output = store / f"system-{i}"
        (output / "bin").mkdir(parents=True)
        (output / "bin/switch-to-configuration").touch()
        (output / "init").touch()
        link = root / f"system-{i}-link"
        link.symlink_to(output)
        if i == 3:
            profile.symlink_to(link.name)
        if i == 2:
            (run / "current-system").symlink_to(output)
        if i == 4:
            (run / "booted-system").symlink_to(output)
        if i in (3, 5) or i > total - 3:
            label = "NixOS" if i == 3 else f"#{i} (today)"
            lines.append(
                f'menuentry "{label}" {{\n linux /kernel init={output}/init quiet\n}}'
            )
    menu.write_text("\n".join(lines))
    return profile, menu, run, store


def test_pin_old_boot_and_rescue(tmp_path):
    p = fixture(tmp_path)
    inv = g.inspect(*p)
    assert inv.candidates(8, 1) == list(range(6, 13))
    assert inv.candidates(10, 6) == [1, 7, 8, 9, 10]
    with pytest.raises(ValueError):
        inv.candidates(8, 100)
    p[1].write_text(p[1].read_text().replace("/system-5/init", "/system-4/init"))
    with pytest.raises(ValueError):
        g.inspect(*p)


def test_small_profile(tmp_path):
    assert g.inspect(*fixture(tmp_path, 6)).candidates(8, 0) == []


def test_no_delete_on_change_or_failure(tmp_path, monkeypatch):
    args = fixture(tmp_path)
    inv = g.inspect(*args)
    monkeypatch.setattr(g, "PROFILE", args[0])
    monkeypatch.setattr(g, "SWITCH", tmp_path / "activation.lock")
    monkeypatch.setattr(g.os, "geteuid", lambda: 0)
    monkeypatch.setattr(g.os.path, "ismount", lambda _: True)
    monkeypatch.setattr(g, "rebuilding", lambda: False)
    reports = iter(
        [inv, inv, g.Inventory(inv.targets, inv.active, inv.booted, 10, inv.visible)]
    )
    monkeypatch.setattr(g, "inspect", lambda: next(reports))
    calls = []

    def command(args, **kw):
        calls.append(args)
        if len(calls) == 1:
            raise OSError("validation failed")

    monkeypatch.setattr(g.subprocess, "run", command)
    with pytest.raises(OSError):
        g.weekly(8, 1)
    with pytest.raises(ValueError, match="Concurrent"):
        g.weekly(8, 1)
    assert all(call[-1] == "--dry-run" for call in calls)
    assert all(Path(call[2]) == args[0] for call in calls)
