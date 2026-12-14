from pathlib import Path

import pytest
from framework_settings.cli import parse
from framework_settings.dialogs import Edit, Menu, Review
from framework_settings.storage import Session
from framework_settings.ui import Settings
from textual.widgets import Input, Static


def test_sections(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(repo.parent)
    monkeypatch.setenv("FRAMEWORK_SETTINGS_REPO", str(repo))
    for section in Session(repo).schema.sections:
        s, name, app, embedded = parse(["--section", section, "--read-only"])
        assert (
            s.repo == repo
            and name == section
            and s.readonly
            and not app
            and not embedded
        )
    with pytest.raises(SystemExit):
        parse(["--section", "general", "--app", "sway"])


@pytest.mark.asyncio
async def test_key_editor(repo: Path) -> None:
    ui = Settings(
        *parse(
            [
                "--repo",
                str(repo),
                "--section",
                "keybindings",
                "--app",
                "neovim",
                "--embedded",
            ]
        )
    )
    async with ui.run_test(size=(95, 28)) as pilot:
        assert "switch" not in ui.menu()
        assert ui.selected() == "keybindings.neovim.Project"
        await pilot.press("j", "k", "enter")
        assert isinstance(ui.screen, Edit)
        await pilot.click("#append")
        await pilot.press("alt+2")
        await pilot.pause()
        assert ui.screen.query_one(Input).value.endswith("<M-2>")
        await pilot.click("#set")
        await pilot.pause()
        assert ui.s.values != ui.s.saved and ui.s.draft.exists()
        await pilot.click("#save")
        await pilot.pause()
        assert isinstance(ui.screen, Review)
        await pilot.click("#cancel")
        await pilot.pause()
        assert ui.s.values != ui.s.saved
        await pilot.press("f2")
        await pilot.click("#confirm")
        await pilot.pause()
        assert (
            Session(repo).saved[ui.selected()][-1] == "<M-2>"
            and not ui.s.draft.exists()
        )
        await pilot.press("f3")
        assert isinstance(ui.screen, Menu)
        await pilot.press("escape", "slash", "h", "o", "s", "t", "enter")
        assert ui.selected() == "general.hostname" and ui.focused.id == "rows"


@pytest.mark.asyncio
async def test_mouse_and_read_only(session: Session) -> None:
    ui = Settings(Session(session.repo, True))
    async with ui.run_test(size=(68, 19)) as pilot:
        await pilot.click("#nav", offset=(2, 2))
        await pilot.pause()
        assert ui.section == "bootloader"
        await pilot.press("enter")
        assert isinstance(ui.screen, Review)
        await pilot.press("escape", "f8")
        assert not ui.s.state.exists()
        assert "build" not in ui.menu()


@pytest.mark.asyncio
async def test_validation_and_reset(session: Session) -> None:
    ui = Settings(session)
    async with ui.run_test() as pilot:
        await pilot.press("enter")
        ui.screen.query_one(Input).value = "invalid host"
        await pilot.press("enter")
        assert isinstance(ui.screen, Edit) and "Invalid" in str(
            ui.screen.query_one("#problem", Static).content
        )
        ui.screen.query_one(Input).value = "studio"
        await pilot.press("enter")
        await pilot.click("#reset")
        await pilot.pause()
        assert isinstance(ui.screen, Review)
        await pilot.click("#confirm")
        await pilot.pause()
        assert (
            session.saved == session.values
            and session.values["general.hostname"] == "framework"
        )


@pytest.mark.asyncio
async def test_failed_build_screen(
    session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    ui = Settings(session, "system")

    def fail(action: str) -> str:
        assert action == "build"
        raise ValueError("fixture failed")

    monkeypatch.setattr(ui.ops, "run", fail)
    async with ui.run_test(size=(90, 26)) as pilot:
        assert ":info" in ui.rows
        await pilot.press("f8")
        await pilot.click("#confirm")
        await pilot.pause()
        assert isinstance(ui.screen, Review) and "fixture failed" in ui.screen.body
        await pilot.press("escape")
        assert not ui.busy


@pytest.mark.asyncio
async def test_profile_and_search_scope(repo: Path) -> None:
    running = repo.parent / "running/etc/framework/settings.json"
    future = repo.parent / "built/etc/framework/settings.json"
    profile = repo.parent / "profile"
    for path, name in [(running, "running"), (future, "future")]:
        path.parent.mkdir(parents=True)
        path.write_text('{"version":1,"values":{"general.hostname":"' + name + '"}}')
    profile.symlink_to(future.parents[2])
    s = Session(repo, active=running, profile=profile)
    s.edit({"general.hostname": "draft", "desktop.lock": 8})
    ui = Settings(s, "desktop")
    async with ui.run_test(size=(60, 18)) as pilot:
        await pilot.press("slash", "h", "o", "s", "t", "enter")
        assert "Active  running" in ui.detail() and "Profile  future" in ui.detail()
        assert "future" in ui.report() and "draft" in ui.report()
        assert ui.query_one("#build").region.right <= 60
        ui.action_execute("section")
        await pilot.pause()
        await pilot.click("#confirm")
        await pilot.pause()
        assert s.values["desktop.lock"] == 8
        assert s.values["general.hostname"] == "framework"
        profile.unlink()
        profile.symlink_to(running.parents[2])
        s.refresh_active()
        assert s.profile_target is None


@pytest.mark.asyncio
async def test_warning_requires_explicit_save(session: Session) -> None:
    key = "keybindings.neovim.Project"
    session.edit({key: ["q"]})
    ui = Settings(session, "keybindings")
    async with ui.run_test() as pilot:
        await pilot.press("f2")
        assert isinstance(ui.screen, Review)
        assert "shadows a common Vim key" in ui.screen.body
        await pilot.click("#cancel")
        await pilot.pause()
        assert Session(session.repo).saved[key] != ["q"]
        await pilot.press("f2")
        await pilot.click("#confirm")
        await pilot.pause()
        assert Session(session.repo).saved[key] == ["q"]
