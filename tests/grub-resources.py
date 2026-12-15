"""Check actual derivations, including PF2 internal names and FAT case collisions."""

import fnmatch
import re
import sys
from pathlib import Path

from PIL import Image


def font_name(path: Path) -> str:
    data = path.read_bytes()
    assert data.startswith(b"FILE\0\0\0\x04PFF2") and b"CHIX" in data, path
    start = data.index(b"NAME") + 4
    size = int.from_bytes(data[start : start + 4], "big")
    return data[start + 4 : start + 4 + size].rstrip(b"\0").decode()


def check(root: Path) -> None:
    files = [p for p in root.rglob("*") if p.is_file()]
    names = [str(p.relative_to(root)) for p in files]
    assert len({n.casefold() for n in names}) == len(names), root
    fonts = {font_name(p) for p in files if p.suffix == ".pf2"}
    for path in files:
        if path.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            with Image.open(path) as image:
                image.load()
    assert (root / "theme.txt").exists()
    for path in root.glob("theme.txt*"):
        text = re.sub(r"(?m)^\s*#.*$", "", path.read_text())
        for font in re.findall(r'font\s*[:=]\s*"([^"]+)"', text):
            assert font in fonts, (path, font)
        for ref in re.findall(
            r'(?:file|desktop-image|terminal-box|\w+_style)\s*[:=]\s*"([^"]+)"', text
        ):
            assert any(fnmatch.fnmatchcase(name, ref) for name in names), (path, ref)


for directory in sys.argv[1:]:
    check(Path(directory))
