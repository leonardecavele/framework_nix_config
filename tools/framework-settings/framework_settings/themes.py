"""Build-time selection of upstream files. Only pinned, hashed archives enter here."""

import sys
from pathlib import Path

from .resources import ASSET, contents


def adjust(text: str, theme: str, resolution: str, layout: str) -> str:
    """Keep the original artwork. Fail the build if a pinned layout changes."""
    edits: list[tuple[str, str]] = []
    if theme == "minimal":
        # The old 35% + 70% box ran off both edges. Anchor the three 70px rows.
        edits = [
            ("left = 35%", "left = 50%-343"),
            ("top = 35%", "top = 50%-116"),
            ("width = 70%", "width = 800"),
            ("height = 70%", "height = 45%+110"),
            ('item_font = "custom"', 'item_font = "Hack Nerd Font Regular 35"'),
        ]
    elif theme == "particle":
        # The instructions overlay must scale with the background image.
        edits = [
            ('terminal-box: "terminal_box_*.png"\n', ""),
            (
                '  file = "info.png"',
                '  width = 100%\n  height = 100%\n  file = "info.png"',
            ),
        ]
        if layout == "window" and resolution == "1024x768":
            edits.extend([("left = 19%", "left = 17%"), ("width = 28%", "width = 32%")])
    elif theme == "oldbios":
        edits = [
            (name + " Regular 16", "MBytePC230 Regular 16")
            for name in ("Mbytepc230", "VGA")
        ]
    elif theme == "marathon" and resolution in {"1024x768", "1280x720", "1280x800"}:
        # A 400px icon overlaps the map legend at these heights.
        edits = [
            ("icon_width = 400%", "icon_width = 210"),
            ("icon_height = 400%", "icon_height = 210"),
            ("item_height = 400%", "item_height = 210"),
            ("left = 39%", "left = 50%-106"),
            ("top = 25%\n  width = 20%", "top = 45%-105\n  width = 240"),
            ("top = 25%\n  width = 27%", "top = 25%-12\n  width = 27%"),
        ]
    elif theme == "bsol":
        edits = [("height = 65%", "height = 45%")]
        if resolution == "1024x768":
            edits.append(("width = 47%", "width = 54%"))
    elif theme == "bgrt":
        edits = [("height = 60%", "height = 50%-110")]
    elif theme == "lain":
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
            edits.append((f"{prop} = {pixel}\n", f"{prop} = {relative}\n"))
    elif theme == "crt" and resolution == "1280x720":
        edits = [("background_4x3.png", "background_16x9.png")]
    for original, replacement in edits:
        if original not in text:
            raise ValueError(f"{theme} layout changed: missing {original!r}")
        text = text.replace(original, replacement)
    return text


def unpack(
    archive: Path,
    theme: str,
    resolution: str,
    layout: str,
    out: Path,
    wide_crt: Path | None = None,
) -> None:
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
    if theme == "crt" and resolution == "1280x720":
        if wide_crt is None:
            raise ValueError("Missing wide CRT archive")
        (bezel,) = [
            data
            for name, data in contents(wide_crt).items()
            if name.endswith("/background_16x9.png")
        ]
        files[prefix + "background_16x9.png"] = bezel
        del files[prefix + "background_4x3.png"]
    out.mkdir()
    (out / "theme.txt").write_text(adjust(text, theme, resolution, layout))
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
    unpack(
        Path(sys.argv[1]),
        sys.argv[2],
        sys.argv[3],
        sys.argv[4],
        Path(sys.argv[5]),
        Path(sys.argv[6]) if len(sys.argv) > 6 else None,
    )
