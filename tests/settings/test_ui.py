from pathlib import Path
from unittest.mock import Mock, PropertyMock

import pytest
from framework_settings import register
from framework_settings.cli import parse
from framework_settings.dialogs import Edit, Menu, Progress, Review
from framework_settings.storage import Session
from framework_settings.themes_ui import ThemePicker
from framework_settings.ui import Settings
from textual.widgets import Input, Static


def test_comparison_units(session):
    session.active = session.saved.copy()
    session.edit({"terminal.opacity": 0.815, "terminal.size": 14})
    assert register.value(session, session.saved, "terminal.opacity") == "78%"
    assert register.value(session, session.values, "terminal.opacity") == "81.5%"
    assert register.value(session, session.values, "terminal.size") == "14 pt"
    assert register.overview(session, "terminal")[2] == "Kitty 18 pt"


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
        await ui.workers.wait_for_complete()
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
        await pilot.click("#tab-bootloader")
        await pilot.pause()
        assert ui.section == "bootloader"
        await pilot.press("enter")
        assert isinstance(ui.screen, ThemePicker)
        await pilot.press("escape", "f8")
        assert not ui.s.state.exists()
        assert "build" not in ui.menu()


@pytest.mark.asyncio
async def test_validation_and_reset(session: Session) -> None:
    ui = Settings(session, "general")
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

    def fail(action: str, reviewed_pin: str) -> str:
        assert action == "build"
        assert reviewed_pin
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
        assert "future" in ui.deployment.report() and "draft" in ui.deployment.report()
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
        await ui.workers.wait_for_complete()
        assert Session(session.repo).saved[key] == ["q"]


@pytest.mark.asyncio
async def test_register_navigation_and_text_input(session: Session) -> None:
    ui = Settings(session)
    async with ui.run_test(size=(120, 32)) as pilot:
        assert ui.selected() == "@bootloader"
        await pilot.press("G")
        assert ui.selected() == "@system"
        await pilot.press("g", "g", "j", "l")
        assert ui.section == "keybindings"
        first = ui.selected()
        await pilot.press("ctrl+d")
        assert ui.rows.index(ui.selected()) > 1
        await pilot.press("ctrl+u")
        assert ui.selected() == first
        await pilot.press("slash", *"neovim", "enter")
        assert "keybindings.neovim.rename" in ui.rows
        before = ui.selected()
        await pilot.press("n")
        assert ui.selected() != before
        await pilot.press("N")
        assert ui.selected() == before
        await pilot.press("escape", "h", "question_mark")
        assert isinstance(ui.screen, Review)
        await pilot.press("q", "slash", *"hostname", "enter", "enter")
        assert isinstance(ui.screen, Edit)
        field = ui.screen.query_one(Input)
        field.value = ""
        await pilot.press(*"hjklqgnG", "slash", "question_mark")
        assert field.value == "hjklqgnG/?"
        await pilot.press("escape", "escape")
        assert session.saved == session.values
        await pilot.resize_terminal(48, 14)
        await pilot.pause()
        assert ui.query_one("#rows").size.height >= 2
        await pilot.click("#tab-bootloader")
        await pilot.press("enter")
        assert isinstance(ui.screen, ThemePicker)
        await pilot.resize_terminal(120, 32)
        await pilot.pause()
        assert ui.screen.query_one("#picture").region.height > 2
        await pilot.press("escape")
        assert session.saved == session.values


@pytest.mark.asyncio
async def test_theme_picker_search_and_recovery(session: Session) -> None:
    ui = Settings(session, "bootloader")
    async with ui.run_test(size=(121, 32)) as pilot:
        await pilot.press("l", "j")
        picker = ui.screen
        assert isinstance(picker, ThemePicker) and picker.selection() == "minegrub"
        await pilot.press("q")
        assert not session.draft.exists()
        await pilot.press("slash", *"lxtharia", "enter", "l", "slash", *"mine", "enter")
        assert (
            isinstance(ui.screen, ThemePicker) and ui.screen.selection() == "minegrub"
        )
        await pilot.press("enter")
        assert session.values["bootloader.theme"] == "minegrub"
        assert session.saved["bootloader.theme"] == "minimal"
        await pilot.press("f2")
        assert isinstance(ui.screen, Review) and "Cannot verify" in ui.screen.body
        await pilot.press("escape")
    other = Session(session.repo)
    assert other.saved["bootloader.theme"] == "minimal"
    recovered = Settings(other, "bootloader")
    async with recovered.run_test() as pilot:
        recovered.action_execute("recover")
        await pilot.pause()
        await pilot.press("enter")
        await pilot.click("#confirm")
        await pilot.pause()
        assert other.values["bootloader.theme"] == "minegrub"


@pytest.mark.asyncio
async def test_toggle_and_choices(session: Session) -> None:
    ui = Settings(session, "neovim")
    async with ui.run_test() as pilot:
        key = ui.selected()
        assert key == "neovim.transparent"
        await pilot.press("space")
        assert session.values[key] is not session.saved[key]
        await pilot.press("space")
        assert session.values == session.saved
        await pilot.press("slash", *"system language", "enter", "l", "j", "l")
        assert session.values["general.language"] != session.saved["general.language"]


def test_offline_previews(session: Session) -> None:
    import base64

    from framework_settings.themes_ui import blocks, image_command, thumbnail

    for slug in session.schema.themes:
        path = thumbnail(slug, "sidebar")
        assert path and path.is_file()
        fallback = blocks(path, 30, 8)
        assert len(fallback.plain.splitlines()) == 8
        data = image_command(1254, path, 0, 1, 30, 8)
        assert data.startswith(b"\0337\033[2;1H\033_Ga=T,") and data.endswith(
            b"\033\\\0338"
        )
        chunks = [
            part.split(b";", 1)[1].split(b"\033\\", 1)[0]
            for part in data.split(b"\033_G")[1:]
        ]
        assert max(map(len, chunks)) <= 4096
        assert base64.b64decode(b"".join(chunks)) == path.read_bytes()
    window = thumbnail("particle", "window")
    assert window and window.exists() and window != thumbnail("particle", "sidebar")
    assert thumbnail("../minimal", "sidebar") is None


@pytest.mark.asyncio
async def test_key_capture_keeps_alternate_and_cancel_is_safe(session: Session) -> None:
    ui = Settings(session, "keybindings", "neovim")
    async with ui.run_test() as pilot:
        await pilot.press("enter")
        await pilot.click("#record")
        await pilot.press("alt+2")
        await pilot.pause()
        assert ui.screen.query_one(Input).value == "<M-2>, <leader>op"
        await pilot.press("escape")
        assert session.saved == session.values and not session.draft.exists()


@pytest.mark.asyncio
async def test_review_navigation_stays_in_dialog(session: Session) -> None:
    ui = Settings(session, "general")
    async with ui.run_test(size=(60, 18)) as pilot:
        await pilot.press("f2")
        assert ui.focused.id == "cancel"
        await pilot.press("l")
        assert ui.focused.id == "confirm"
        await pilot.press("left")
        assert ui.focused.id == "cancel"
        await pilot.press("enter")
        assert not session.state.exists()


def test_review_follows_the_current_draft(session: Session) -> None:
    ui = Settings(session, "desktop")
    message = "Low battery must be above the critical threshold"
    assert message not in ui.deployment.report()
    session.edit({"desktop.batteryWarning": 9})
    assert message in ui.deployment.report()
    session.edit(session.saved)
    assert message not in ui.deployment.report()


def test_progress_handles_log_rotation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    log = tmp_path / "build.log"
    log.write_text("Building\n")
    ops = Mock()
    # The worker clears the previous path before opening the next operation's log.
    type(ops).log = PropertyMock(side_effect=[log, None, tmp_path / "missing.log"])
    progress = Progress(ops)
    live = Mock()
    monkeypatch.setattr(progress, "query_one", lambda *_: live)
    for _ in range(3):
        progress.tick()
    live.update.assert_called_once_with("Building")
