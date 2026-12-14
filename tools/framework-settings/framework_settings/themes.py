"""Build-time selection of upstream files. Only pinned, hashed archives enter here."""

import sys
from pathlib import Path

from .resources import ASSET, contents


def unpack(archive: Path, theme: str, resolution: str, layout: str, out: Path) -> None:
    files = contents(archive)
    config = "theme.txt"
    if theme == "marathon":
        height = {"1600x900": "900", "2560x1440": "1440"}.get(resolution, "1080")
        config = f"theme_{height}p.txt"
    variant = {"3840x2160": "4k", "2560x1440": "2k"}.get(resolution, "1080p")
    choices = [
        n
        for n in files
        if n.endswith("/" + config)
        and (theme != "particle" or f"/{variant}/Particle-circle-{layout}/" in n)
    ]
    if len(choices) != 1:
        raise ValueError(f"Unexpected {theme} layout")
    text = files[choices[0]].decode()
    prefix = choices[0][: -len(config)]
    if theme == "bgrt":
        prefix += "theme/"
        text = text.replace("height = 60%", "height = 50%-110")
    if theme == "lain":
        # The fixed 1152 px origin hides the entire menu on smaller GOP modes.
        for prop, pixel, relative in [
            ("left", 1152, "60%"),
            ("left", 371, "40%-395"),
            ("top", 240, "50%-300"),
            ("top", 375, "50%-165"),
            ("top", 443, "50%-97"),
            ("top", 676, "50%+136"),
            ("top", 787, "50%+247"),
        ]:
            text = text.replace(f"{prop} = {pixel}\n", f"{prop} = {relative}\n")
    if theme == "bsol":
        text = text.replace("height = 65%", "height = 45%")
    out.mkdir()
    (out / "theme.txt").write_text(text)
    for path, blob in files.items():
        name = path.removeprefix(prefix)
        # Upstream ships two case variants which collide on the FAT ESP.
        if theme == "particle" and name == "icons/openSUSE.png":
            continue
        if (
            path.startswith(prefix)
            and ASSET.fullmatch(name)
            and not name.startswith("icons-bkp/")
        ):
            dest = out / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(blob)


if __name__ == "__main__":
    unpack(Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4], Path(sys.argv[5]))
