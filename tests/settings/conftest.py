import shutil
from pathlib import Path

import pytest
from framework_settings.storage import Session


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    root = tmp_path / "trusted clone"
    root.mkdir()
    (root / "configuration.nix").touch()
    source = Path(__file__).resolve().parents[2]
    shutil.copyfile(source / "nixpkgs-channel", root / "nixpkgs-channel")
    (root / "settings").mkdir()
    shutil.copytree(source / "settings/palettes", root / "settings/palettes")
    for name in ("schema.json", "themes.json"):
        shutil.copyfile(source / "settings" / name, root / "settings" / name)
    (root / "settings/preferences.json").write_text('{"version":1,"values":{}}\n')
    return root


@pytest.fixture
def session(repo: Path) -> Session:
    # Never pair the synthetic active path with the host's real boot profile.
    return Session(repo, active=repo / "absent", profile=repo / "absent-profile")
