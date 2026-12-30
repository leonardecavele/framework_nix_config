"""Keyboard and pointer navigation, with system actions replaced by spies."""

from unittest.mock import AsyncMock, Mock

import pytest
from framework_settings.cli import parse
from framework_settings.daily import Daily, Panel
from framework_settings.dialogs import List, Menu, Review
from framework_settings.ui import Settings
from framework_settings.update_view import primary, restriction
from framework_settings.updates import UpdateStatus
from framework_settings.updates_ui import Updates
from textual.widgets import Static


def status(state):
    return UpdateStatus(
        state=state,
        message="Check [local] status",
        current="26.11.2400.123456abcdef",
        candidate="26.11.2500.123456abcdef",
        details="One\nTwo\nThree\nFour",
    )


def installed(session):
    session.active = session.saved.copy()
    session.profile_available = True
    session.profile_target = session.scheduled = None
    return session


def test_unavailable_actions_explain_the_next_step(session):
    ready = status("ready")
    assert not primary(ready, session, False)
    assert "Cannot verify" in restriction(ready, session, False)
    installed(session)
    assert primary(ready, session, False) == "review"
    session.active["general.hostname"] = "previous"
    assert not primary(ready, session, False)
    assert "Overview" in restriction(ready, session, False)
    session.unverified = "boot"
    assert "Previous operations" in restriction(ready, session, False)
    assert not primary(ready, session, False)


@pytest.mark.asyncio
async def test_hidden_shortcuts_and_shared_search(session, monkeypatch):
    ui = Settings(installed(session), "updates", embedded=True)
    operation = AsyncMock()
    monkeypatch.setattr(ui.deployment, "operation", operation)
    monkeypatch.setattr(ui.deployment.updates, "status", lambda: status("idle"))
    async with ui.run_test(size=(70, 18)) as pilot:
        assert not {"switch", "rollback"}.intersection(ui.menu())
        await pilot.press("f2", "f8", "f4", "f6")
        operation.assert_not_awaited()
        assert len(ui.screen_stack) == 1
        await pilot.press("slash", *"nixpkgs")
        assert ":updates" in ui.rows
        await pilot.press("escape", "escape", "f8")
        operation.assert_awaited_once_with("build")


@pytest.mark.asyncio
async def test_updates_access_and_resize(session, monkeypatch):
    ui = Settings(installed(session), "system")
    read = Mock(return_value=status("idle"))
    prepare = AsyncMock()
    monkeypatch.setattr(ui.deployment.updates, "status", read)
    monkeypatch.setattr(ui.deployment, "prepare_update", prepare)
    async with ui.run_test(size=(120, 32)) as pilot:
        assert ":updates" in ui.rows
        read.assert_not_called()
        await pilot.click("#tab-updates")
        await pilot.pause()
        assert ui.section == "updates" and ui.focused.id == "update-actions"
        assert "[local]" in str(ui.query_one("#update-message", Static).content)
        prepare.assert_not_awaited()
        await pilot.press("enter")
        prepare.assert_awaited_once()
        ui.hint()
        for size in ((80, 24), (48, 14), (120, 32)):
            await pilot.resize_terminal(*size)
            await pilot.pause()
            hint = str(ui.query_one("#status", Static).content)
            assert "Refresh" in hint and "Back" in hint and len(hint) <= size[0] - 2
            for bar in ("#nav", "#bar"):
                assert all(
                    b.region.right <= ui.query_one(bar).region.right
                    for b in ui.query(bar + " Button")
                )
            assert ui.query_one("#update-actions").region.height >= 3
            assert ui.query_one("#update-info").region.height >= 3
        await pilot.press("escape", "f3")
        assert isinstance(ui.screen, Menu)
        actions = ui.screen.query_one(List)
        actions.highlighted = actions.get_option_index("updates")
        await pilot.press("enter")
        assert ui.section == "updates" and ui.focused.id == "update-actions"
        await pilot.press("slash", *"host", "enter")
        assert ui.selected() == "general.hostname"
        await pilot.press("escape")
        assert ui.focused.id == "update-actions"
        await pilot.press("f1")
        assert isinstance(ui.screen, Panel) and ui.screen.page == "maintenance"
        await pilot.press("enter")
        assert ui.section == "updates" and ui.focused.id == "update-actions"
        prepare.assert_awaited_once()


@pytest.mark.asyncio
async def test_background_result_does_not_change_action_under_cursor(repo, monkeypatch):
    ui = Settings(*parse(["--repo", str(repo), "--section", "updates"]))
    installed(ui.s)
    read = Mock(return_value=status("building"))
    review, report = AsyncMock(), AsyncMock()
    monkeypatch.setattr(ui.deployment.updates, "status", read)
    monkeypatch.setattr(ui.deployment, "install_update", review)
    monkeypatch.setattr(ui.deployment, "update_report", report)
    async with ui.run_test(size=(70, 18)) as pilot:
        rows = ui.query_one("#update-actions", List)
        assert rows.highlighted_option.id == "report"
        read.return_value = status("ready")
        await pilot.press("f5", "enter")
        report.assert_awaited_once()
        review.assert_not_awaited()
        await pilot.press("k", "enter")
        review.assert_awaited_once_with(read.return_value)
        await pilot.press("j", "j", "enter")
        assert isinstance(ui.screen, Panel) and ui.screen.page == "backups"
        await pilot.press("escape", "j", "enter")
        assert ui.section == "system"


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["--read-only", "--embedded", "draft"])
async def test_restricted_update_actions(repo, mode, monkeypatch):
    flags = [] if mode == "draft" else [mode]
    ui = Settings(*parse(["--repo", str(repo), "--section", "updates", *flags]))
    installed(ui.s)
    if mode == "draft":
        ui.s.edit({"general.hostname": "draft"})
    read = Mock(return_value=status("ready"))
    monkeypatch.setattr(ui.deployment.updates, "status", read)
    async with ui.run_test(size=(80, 24)):
        rows = ui.query_one("#update-actions", List)
        assert [o.id for o in rows.options] == ["report", "backups", "system"]
        read.return_value = status("idle")
        ui.query_one(Updates).show_status()
        assert ("prepare" in {o.id for o in rows.options}) == (mode == "--embedded")
        assert ui.s.values["general.hostname"] == (
            "draft" if mode == "draft" else "framework"
        )


@pytest.mark.asyncio
async def test_real_review_defaults_to_cancel(session, monkeypatch):
    ui = Settings(installed(session), "updates")
    install = Mock()
    monkeypatch.setattr(ui.deployment.updates, "status", lambda: status("ready"))
    monkeypatch.setattr(ui.deployment.updates, "install", install)
    async with ui.run_test(size=(80, 24)) as pilot:
        await pilot.press("enter")
        assert isinstance(ui.screen, Review) and ui.focused.id == "cancel"
        assert status("ready").candidate in ui.screen.body
        await pilot.press("enter")
        install.assert_not_called()
        assert not session.state.exists()


@pytest.mark.asyncio
async def test_unavailable_report_recovers_on_refresh(session, monkeypatch):
    ui = Settings(installed(session), "updates")
    read = Mock(side_effect=PermissionError("Access denied"))
    monkeypatch.setattr(ui.deployment.updates, "status", read)
    async with ui.run_test() as pilot:
        assert "Access denied" in str(ui.query_one("#update-message", Static).content)
        rows = ui.query_one("#update-actions", List)
        assert rows.highlighted_option.id == "report"
        read.side_effect = None
        read.return_value = status("idle")
        await pilot.press("f5")
        assert rows.get_option_index("prepare") == 0
        assert rows.highlighted_option.id == "report"


@pytest.mark.asyncio
async def test_daily_update_link_keeps_readonly(monkeypatch):
    from framework_settings import local

    monkeypatch.setattr(
        local,
        "active",
        lambda: {
            "system.autoPrepare": True,
            "system.retention": False,
            "system.keep": 8,
        },
    )
    open_config = Mock()
    monkeypatch.setattr(Panel, "native", open_config)
    app = Daily("maintenance", readonly=True)
    async with app.run_test() as pilot:
        summary = str(app.screen.query_one("#summary", Static).content)
        assert "Weekly on AC" in summary and "Off" in summary and "Keep" not in summary
        await pilot.press("enter")
        open_config.assert_called_once_with(
            "framework-config", "--section", "updates", "--read-only"
        )
