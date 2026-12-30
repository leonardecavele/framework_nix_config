"""Run with GTK 4 in an isolated graphical session. Never call systemd or sudo."""

import os
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from framework_settings.updates import UpdateStatus


@pytest.fixture(autouse=True)
def desktop_display(monkeypatch):
    monkeypatch.delenv("NVIM", raising=False)
    if not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        pytest.skip("Needs a graphical test session")
    pytest.importorskip("gi")
    from framework_settings.gtk_window import Gdk, Gtk

    Gtk.init()
    if not Gdk.Display.get_default():
        pytest.skip("No GTK display")


def test_quick_panel_cancels_pending_sliders(monkeypatch):
    from framework_settings.gtk_settings import Settings
    from framework_settings.gtk_window import GLib

    monkeypatch.setattr(Settings, "load", lambda _: None)
    view = Settings("quick", False, {"width": 800, "height": 600})
    monkeypatch.setattr(view, "set_audio", Mock())
    monkeypatch.setattr(view, "background", Mock())
    context = GLib.MainContext.default()
    try:
        view.watcher = Mock()
        view.queue_refresh(view.watcher)
        scheduled = view.refresh_id
        view.refresh()
        item = view.slider(30, "Sun", None, "Brightness")
        scale = item.get_first_child().get_next_sibling()
        scale.set_value(45)
        scale.set_value(50)
        (pending,) = view.changes.values()
    finally:
        view.finish()
    assert not view.changes
    assert context.find_source_by_id(pending) is None
    assert context.find_source_by_id(scheduled) is None


def test_launcher_can_search_apps_with_damaged_history(repo):
    from framework_settings.gtk_projects import Projects
    from framework_settings.local import Local

    path = Local("projects").path
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text("{")
    bar = SimpleNamespace(
        catalog=SimpleNamespace(
            apps=["Test app"],
            title=str,
            image=lambda _: "application-x-executable",
            identify=lambda _: None,
        ),
        desktop=SimpleNamespace(prefs={}),
        tasks=SimpleNamespace(pins=[]),
        open=Mock(),
    )
    view = Projects(False, bar, "menu")
    try:
        view.scan()
        view.choose_tab("Projects")
        assert not view.actions.get_sensitive()
        assert "projects.json" in view.status.get_text()
        view.search.set_text("Test app")
        view.choose_tab("All")
        view.submit()
        bar.open.assert_called_once_with("Test app")
        assert path.read_text() == "{"
    finally:
        view.finish()


def test_launcher_keeps_selection_when_project_scan_finishes(repo, monkeypatch):
    from framework_settings.gtk_projects import Projects

    opened = []
    bar = SimpleNamespace(
        catalog=SimpleNamespace(
            apps=["Test app", "Test tool"],
            title=str,
            image=lambda _: "application-x-executable",
            identify=lambda _: None,
        ),
        desktop=SimpleNamespace(prefs={}),
        open=opened.append,
    )
    view = Projects(False, bar, "search")
    try:
        callbacks = []
        monkeypatch.setattr(view, "background", lambda _, done: callbacks.append(done))
        view.scan()
        view.search.set_text("test")
        view.render()
        view.select(1)
        callbacks.pop()({repo / "test": set()})
        assert view.results[view.index][4] == "Test tool"
        view.submit()
        assert opened == ["Test tool"]
    finally:
        view.finish()


def test_hidden_checkout_tracks_disk_without_dropping_drafts(repo):
    from framework_settings.cli import parse
    from framework_settings.gtk_desktop import Desktop
    from framework_settings.storage import Session

    owner = SimpleNamespace(
        parse=parse,
        prefs={"appearance.size": 13},
        prepared=None,
        configs={},
        finished=lambda *_: None,
        paint=lambda *_: None,
        blur=lambda *_: False,
    )

    def open_config(*options):
        return Desktop.build(
            owner,
            "config",
            ["--repo", str(repo), *options],
            {"width": 1024, "height": 768},
        )

    try:
        original = open_config()
        assert original.page == "appearance"
        external = Session(repo)
        external.edit({"general.hostname": "external"})
        external.save()
        updated = open_config("--section=overview")
        assert original.closed and updated.page == "overview"
        assert updated.s.saved["general.hostname"] == "external"
        updated.s.edit({"general.hostname": "draft"})
        external.edit({"general.hostname": "newer"})
        external.save()
        assert open_config() is updated and updated.s.draft.exists()
        assert updated.s.values["general.hostname"] == "draft"
        with pytest.raises(ValueError, match="changed on disk"):
            updated.s.save()
        assert Session(repo).saved["general.hostname"] == "newer"
    finally:
        for config in list(owner.configs.values()):
            config.finish()


def test_update_review_and_search(session, monkeypatch):
    from framework_settings.cli import parse
    from framework_settings.gtk_config import Config
    from framework_settings.gtk_desktop import Desktop
    from framework_settings.gtk_window import Gdk, GLib, Gtk

    def wait_for(condition):
        deadline = time.monotonic() + 30
        while not condition():
            assert time.monotonic() < deadline
            GLib.MainContext.default().iteration(False)
            time.sleep(0.005)

    def buttons(widget):
        if isinstance(widget, Gtk.Button):
            yield widget
        for child in widget:
            yield from buttons(child)

    owner = SimpleNamespace(
        prefs={"appearance.size": 13},
        paint=lambda *_: None,
        finished=lambda *_: None,
        blur=lambda *_: False,
        parse=parse,
        prepared=None,
    )
    session.active = session.saved.copy()
    session.profile_available = True
    config = Config(session, "general", "", False, 1024, 768, owner)
    manager = config.deployment.updates
    requests = []
    status = UpdateStatus(
        state="ready", message="Build passed", result="/nix/store/test-system"
    )
    monkeypatch.setattr(manager, "status", lambda: status)
    monkeypatch.setattr(manager, "request", lambda: requests.append("request"))
    monkeypatch.setattr(manager, "install", lambda _: requests.append("install"))

    def primary():
        return [b for b in buttons(config.body) if b.has_css_class("primary")]

    try:
        config.show()
        wait_for(config.win.get_mapped)
        config.search.set_text("nixos update")
        config.search.emit("activate")
        destination = config.win.get_focus()
        assert isinstance(destination, Gtk.Button)
        assert config.page == "general" and not requests
        destination.emit("clicked")
        assert config.page == "updates" and not config.apply.get_visible()
        assert config.update_report.get_visible()
        wait_for(primary)
        with monkeypatch.context() as keys:
            keys.setattr(config, "task", lambda *_: pytest.fail("Hidden action"))
            for key in (Gdk.KEY_F2, Gdk.KEY_F6, Gdk.KEY_F8):
                assert config.key(None, key, 0, 0)
        (review,) = primary()
        assert review.get_label() == "Review update"
        review.emit("clicked")
        wait_for(lambda: config.modal and config.modal.get_mapped())
        cancel = config.modal.get_focus()
        assert isinstance(cancel, Gtk.Button) and cancel.get_label() == "Cancel"
        cancel.emit("clicked")
        wait_for(lambda: not config.busy)
        assert not requests

        for state in ("checking", "testing", "pending"):
            status = UpdateStatus(state=state)
            config.key(None, Gdk.KEY_F5, 0, 0)
            assert not primary()
        status = UpdateStatus()
        config.key(None, Gdk.KEY_F5, 0, 0)
        (prepare,) = primary()
        prepare.emit("clicked")
        wait_for(lambda: not config.busy)
        assert requests == ["request"]
        config.go("system")
        assert not config.update_report.get_visible()
        key = "system.autoPrepare"
        config.change(key)
        wait_for(lambda: not config.busy)
        assert session.saved[key] != session.values[key]
        assert config.win.get_focus().has_css_class("edited")
        # A launcher request must reuse the checkout and preserve its private draft.
        owner.visible = config
        owner.configs = {(session.repo, False, False): config}
        Desktop.hide(owner)
        restored = Desktop.build(
            owner,
            "config",
            ["--repo", str(session.repo), "--section=updates"],
            {"width": 1024, "height": 768},
        )
        assert restored is config and config.page == "updates"
        restored.show()
        wait_for(config.win.get_mapped)
        assert session.draft.exists() and not primary()
        config.search.set_text("no-such-setting")
        assert config.key(None, Gdk.KEY_Escape, 0, 0)
        assert not config.closed and not config.search.get_text()
        assert session.saved != session.values

        config.win.set_default_size(710, 520)
        owner.prefs["appearance.size"] = 20
        config.draw()
        assert config.footer.get_orientation() == Gtk.Orientation.VERTICAL
        owner.prefs["appearance.size"] = 13
        config.draw()
        assert config.footer.get_orientation() == Gtk.Orientation.HORIZONTAL
        config.menu_toggle()
        assert config.sidebar.get_visible() and not config.content.get_visible()
        assert config.key(None, Gdk.KEY_Escape, 0, 0)
        assert config.content.get_visible() and config.page == "updates"
        session.edit(session.saved)
        session.readonly = True
        config.updated()
        assert not primary() and not config.apply.get_visible()
    finally:
        config.finish()
