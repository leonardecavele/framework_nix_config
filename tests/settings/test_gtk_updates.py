"""Run with GTK 4 in an isolated graphical session. Never call systemd or sudo."""

import os
import time
from types import SimpleNamespace

import pytest
from framework_settings.updates import UpdateStatus


def test_update_review_and_search(session, monkeypatch):
    monkeypatch.delenv("NVIM", raising=False)
    if not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        pytest.skip("Needs a graphical test session")
    pytest.importorskip("gi")
    from framework_settings.cli import parse
    from framework_settings.gtk_config import Config
    from framework_settings.gtk_desktop import Desktop
    from framework_settings.gtk_window import Gdk, GLib, Gtk

    Gtk.init()
    if not Gdk.Display.get_default():
        pytest.skip("No GTK display")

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
        paint=lambda *_: None,
        finished=lambda *_: None,
        blur=lambda *_: False,
        parse=parse,
        prepared=None,
    )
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
        wait_for(primary)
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
