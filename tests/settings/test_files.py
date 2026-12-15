import subprocess
from pathlib import Path

import pytest
from framework_settings import files


@pytest.mark.parametrize(
    "filename",
    ["test.pdf", "é space.pdf", 'a"b.pdf', "-flag.pdf", "$(touch BAD).pdf", "README"],
)
def test_open_arguments(tmp_path, filename, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / filename
    path.write_text("test")
    mime = "text/plain" if filename == "README" else "application/pdf"
    seen = []

    def mock(*argv):
        seen.append(argv)
        return mime

    monkeypatch.setattr(files, "run", mock)
    for name in (filename, str(path)):
        assert files.resolve(name, {mime: "test.desktop"}) == (mime, str(path))
        assert seen[-1] == ("xdg-mime", "query", "filetype", str(path))
    assert not Path("BAD").exists()


def test_refuse_unsafe(tmp_path, monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    with pytest.raises(ValueError, match="graphical"):
        files.open_target(["x"])
    with pytest.raises(FileNotFoundError):
        files.resolve(str(tmp_path / "missing"), {})
    path = tmp_path / "executable"
    path.touch(mode=0o700)
    for name in ("file:///tmp/x", "mailto:user", "ftp://server", str(path)):
        with pytest.raises(ValueError):
            files.resolve(name, {})
    path.chmod(0o600)
    monkeypatch.setattr(files, "run", lambda *argv: "application/octet-stream")
    with pytest.raises(ValueError):
        files.resolve(str(path), {})
    assert files.resolve("https://example.org", {}) == (
        "x-scheme-handler/https",
        "https://example.org",
    )
    assert files.resolve(str(tmp_path), {})[0] == "inode/directory"


def test_gio_launch_does_not_wait_for_viewer(monkeypatch, tmp_path):
    entry = tmp_path / "applications" / "test.desktop"
    entry.parent.mkdir()
    entry.touch()
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-test")
    monkeypatch.setattr(Path, "read_text", lambda self: "{}")
    monkeypatch.setattr(files, "handlers", lambda mime: [entry.name])
    seen = []

    def launch(argv, **kwargs):
        seen.append(argv)
        for stream in ("stdin", "stdout", "stderr"):
            assert kwargs[stream] == subprocess.DEVNULL
        return subprocess.CompletedProcess(argv, 0 if len(seen) == 1 else 1)

    monkeypatch.setattr(subprocess, "run", launch)
    files.open_target([str(tmp_path)])
    assert seen == [("gio", "launch", str(entry), str(tmp_path))]
    with pytest.raises(RuntimeError, match="gio failed"):
        files.open_target([str(tmp_path)])
