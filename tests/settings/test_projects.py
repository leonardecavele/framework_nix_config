from pathlib import Path

import pytest
from framework_settings import ideavim, projects
from framework_settings.daily import Daily
from framework_settings.dialogs import Menu
from framework_settings.local import Local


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
