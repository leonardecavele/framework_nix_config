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
