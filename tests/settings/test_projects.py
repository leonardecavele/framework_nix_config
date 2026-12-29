from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from framework_settings import ideavim, projects
from framework_settings.daily import Daily
from framework_settings.dialogs import Menu
from framework_settings.local import DesktopState, Local
from framework_settings.project_actions import project_action


def test_project_history_round_trips_unicode_paths(repo):
    state = DesktopState("projects")
    data = {"manual": [str(repo / "日本語\u3000課題")]}
    state.save(data)
    with pytest.raises(ValueError, match="manual"):
        state.save({"manual": ["unpaired\ud800"]})
    assert DesktopState("projects").data == data


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "raw", ["{", '{"roots":5}', '{"exceptions":[]}', '{"recent":[null]}']
)
async def test_bad_history_disables_only_project_actions(repo, raw):
    path = Local("projects").path
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(raw)
    picker = SimpleNamespace(local=DesktopState("projects"))
    with pytest.raises(ValueError, match="projects.json"):
        await project_action(picker, "open", repo)
    assert path.read_text() == raw


@pytest.mark.asyncio
async def test_cancelled_editor_and_stale_save_leave_no_local_draft(repo, monkeypatch):
    state = DesktopState("projects")
    state.save({"manual": [str(repo)]})
    picker = SimpleNamespace(
        local=state,
        preferred=lambda _: "Choose editor",
        editors={"Neovim": "nvim"},
        choose=AsyncMock(return_value="save-Neovim"),
        review=AsyncMock(return_value=False),
    )
    monkeypatch.setattr(
        projects, "launch", Mock(side_effect=ValueError("direnv blocked"))
    )
    assert not await project_action(picker, "editor", repo)
    assert state.data == {"manual": [str(repo)]}

    Local("projects").save({"roots": []})
    picker.review.return_value = True
    with pytest.raises(ValueError, match="changed externally"):
        await project_action(picker, "forget", repo)
    assert state.data == {"manual": [str(repo)]}
    assert Local("projects").data == {"roots": []}


def test_project_priority_and_isolation(repo, monkeypatch):
    one = repo / "team" / "demo"
    two = repo / "other" / "demo"
    for parent in (one, two, repo / "node_modules" / "hidden"):
        parent.mkdir(parents=True)
        (parent / "go.mod").touch()
    (one / "loop").symlink_to(repo)
    (two / "package.json").touch()
    data = {"roots": [str(repo)]}
    found = projects.discover(data)
    assert found == {one: {"go"}, two: {"go", "web"}}
    prefs = {"editors.default": "JetBrains", "editors.go": "Default"}
    assert projects.preferred(one, found[one], data, prefs) == "GoLand"
    assert projects.preferred(two, found[two], data, prefs) == "Choose editor"
    prefs["editors.go"] = "Neovim"
    assert projects.preferred(one, found[one], data, prefs) == "Neovim"
    data["exceptions"] = {str(one): "GoLand"}
    assert projects.preferred(one, found[one], data, prefs) == "GoLand"
    calls = []
    monkeypatch.setenv("ZELLIJ", "1")
    monkeypatch.setattr(
        projects, "detached", lambda *argv, **kw: calls.append((argv, kw))
    )
    for path in (one, two):
        projects.launch(path, "nvim")
    assert calls[0][0][6] != calls[1][0][6]
    assert "ZELLIJ" not in calls[0][1]["env"]
    with pytest.raises(ValueError):
        projects.folder(Path.home())


def test_ideavim(session):
    rc = ideavim.config(session.values | {"keybindings.neovim.rename": ["<leader>re"]})
    assert "nmap <leader>re <Action>(RenameElement)" in rc
    assert "nmap <leader>rn" not in rc and "imap " not in rc
    assert "nmap gd <Action>(GotoDeclaration)" in rc


@pytest.mark.asyncio
async def test_project_input_never_triggers_actions(repo, monkeypatch):
    path = repo.parent / "projects" / "qhrj"
    path.mkdir(parents=True)
    (path / "go.mod").touch()
    calls = []
    monkeypatch.setattr(projects, "launch", lambda *args: calls.append(args))
    app = Daily("projects")
    async with app.run_test() as pilot:
        await pilot.pause()
        await pilot.press("q", "h", "r", "j", "f4")
        await pilot.pause()
        assert isinstance(app.screen, Menu)
        await pilot.press("escape", "enter")
        await pilot.pause()
    assert calls == [(path, "nvim")]
    assert Local("projects").data["recent"] == [str(path)]
