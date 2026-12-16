"""Import local assets without executing installers or extracting archive paths."""

import hashlib
import io
import lzma
import os
import re
import stat
import tarfile
import tempfile
import zipfile
import zlib
from collections.abc import Iterator
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from PIL import Image

MAX_FILE = 24 * 1024**2
MAX_TOTAL = 48 * 1024**2
MAX_FILES = 512
LOCAL = re.compile("local-[a-f0-9]{64}")
ASSET = re.compile(r"(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_.-]+\.(?:png|jpg|jpeg|pf2)")
Files = dict[str, bytes]


def regular(path: Path, limit: int = MAX_FILE, *, importing: bool = False) -> bytes:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError(
            f"Expected a regular file up to {limit // 1024} KiB: {path.name}"
        )
    with open(
        path, "rb", opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW | os.O_NONBLOCK)
    ) as src:
        opened = os.fstat(src.fileno())
        if not os.path.samestat(opened, info):
            raise ValueError(f"File replaced while opening: {path.name}")
        # Optimised Nix store files may legitimately be hard-linked.
        if importing and opened.st_nlink != 1:
            raise ValueError(f"Refusing a hard-linked import: {path.name}")
        data = src.read(limit + 1)
    if len(data) > limit:
        raise ValueError("File is too large")
    return data


def safe_name(name: str) -> str:
    path = PurePosixPath(name)
    if (
        path.is_absolute()
        or ".." in path.parts
        or "\\" in name
        or len(name) > 240
        or len(path.parts) > 8
        or any(ord(c) < 32 for c in name)
    ):
        raise ValueError("Unsafe path in theme")
    return str(path)


def members(path: Path, importing: bool) -> Iterator[tuple[str, bytes]]:
    if path.is_symlink():
        raise ValueError("Refusing a symbolic link")
    if path.is_dir():
        for item in path.rglob("*"):
            name = safe_name(item.relative_to(path).as_posix())
            if item.is_symlink():
                raise ValueError("Theme links are not allowed")
            yield name, b"" if item.is_dir() else regular(item, importing=importing)
        return
    raw = io.BytesIO(regular(path, importing=importing))
    if zipfile.is_zipfile(raw):
        with zipfile.ZipFile(raw) as z:
            for entry in z.infolist():
                kind = stat.S_IFMT(entry.external_attr >> 16)
                if kind not in (0, stat.S_IFREG, stat.S_IFDIR) or entry.flag_bits & 1:
                    raise ValueError("Link, encrypted or special ZIP entry")
                name = safe_name(entry.filename)
                if entry.file_size > MAX_FILE:
                    raise ValueError("Oversized ZIP member")
                with z.open(entry) as reader:
                    yield name, reader.read(MAX_FILE + 1)
    else:
        raw.seek(0)
        with tarfile.open(fileobj=raw, mode="r|*") as archive:
            for member in archive:
                name = safe_name(member.name)
                if member.isdir():
                    yield name, b""
                elif not member.isfile() or member.size > MAX_FILE or member.sparse:
                    raise ValueError("Link, oversized or special TAR entry")
                else:
                    reader = archive.extractfile(member)
                    if reader is None:
                        raise ValueError("Unreadable TAR entry")
                    yield name, reader.read(MAX_FILE + 1)


def contents(path: Path, *, importing: bool = False) -> Files:
    data: Files = {}
    total = 0
    try:
        for name, raw in members(path, importing):
            total += len(raw)
            if (
                name in data
                or len(data) >= MAX_FILES
                or total > MAX_TOTAL
                or len(raw) > MAX_FILE
            ):
                raise ValueError("Duplicate entry or theme size limit exceeded")
            data[name] = raw
    except (
        tarfile.TarError,
        zipfile.BadZipFile,
        RuntimeError,
        EOFError,
        zlib.error,
        lzma.LZMAError,
    ) as exc:
        raise ValueError("Invalid theme archive") from exc
    return data


def image(raw: bytes, wallpaper: bool = False) -> str:
    try:
        with Image.open(io.BytesIO(raw), formats=["PNG", "JPEG"]) as pic:
            if pic.width * pic.height > 24_000_000 or getattr(
                pic, "is_animated", False
            ):
                raise ValueError("Expected a single frame up to 24 megapixels")
            if wallpaper and (pic.width < 320 or pic.height < 200):
                raise ValueError("Wallpaper must be at least 320 × 200")
            pic.load()
            return "png" if pic.format == "PNG" else "jpg"
    except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("Unreadable PNG or JPEG") from exc


def check_theme(data: Files) -> None:
    raw = data.get("theme.txt", b"")
    if not raw or len(raw) > 65536:
        raise ValueError("Need one theme.txt up to 64 KiB")
    text = raw.decode("utf-8")
    if not re.search(r"(?m)^\s*\+\s*boot_menu\s*\{", text) or text.count(
        "{"
    ) != text.count("}"):
        raise ValueError("Missing or incomplete GRUB boot_menu")
    for line in text.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if not re.match(
            r"^\s*(?:[A-Za-z0-9_-]+\s*[:=]|[{}]|\+\s*(?:boot_menu|canvas|image|label|progress_bar|circular_progress|hbox|vbox)\b)",
            line,
        ):
            raise ValueError("Unsupported GRUB theme statement")
        if (
            ".." in line
            or any(c in line for c in "$\x00\\;~\x60")
            or re.search(r'["=\s:]/', line)
            or re.search(r"(?i)^\s*(?:source|exec|insmod|configfile|menuentry)\b", line)
        ):
            raise ValueError("Unsupported theme syntax or external reference")
        pattern = (
            r'\b(?:file|desktop-image|terminal-box|\w+_style)\s*[:=]\s*("[^"]*"|\S+)'
        )
        for ref in re.findall(pattern, line):
            ref = ref.strip('"')
            if not ASSET.fullmatch(ref.replace("*", "c")) or not any(
                fnmatchcase(n, ref) for n in data
            ):
                raise ValueError(f"Missing or invalid asset: {ref}")
    if len(set(map(str.casefold, data))) != len(data):
        raise ValueError("Asset names collide on an EFI partition")
    for name, blob in data.items():
        if name == "theme.txt":
            continue
        if not ASSET.fullmatch(name) or safe_name(name) != name:
            raise ValueError("Invalid theme asset name")
        if name.endswith(".pf2"):
            if not blob.startswith(b"FILE\x00\x00\x00\x04PFF2") or b"CHIX" not in blob:
                raise ValueError("Invalid GRUB font")
        elif image(blob) != name.rsplit(".", 1)[1].replace("jpeg", "jpg"):
            raise ValueError(f"Incorrect image extension: {name}")


def theme(path: Path) -> Files:
    files = contents(path, importing=True)
    roots = [n for n in files if PurePosixPath(n).name == "theme.txt"]
    if len(roots) != 1:
        raise ValueError("Choose a directory or archive with exactly one theme.txt")
    prefix = roots[0][: -len("theme.txt")]
    data = {"theme.txt": files[roots[0]]}
    for name, blob in files.items():
        if name.startswith(prefix) and ASSET.fullmatch(name[len(prefix) :]):
            data[name[len(prefix) :]] = blob
    check_theme(data)
    return data


def identifier(data: Files) -> str:
    digest = hashlib.sha256()
    for name, raw in sorted(data.items()):
        digest.update(name.encode() + b"\0" + hashlib.sha256(raw).digest())
    return "local-" + digest.hexdigest()


def verify(path: Path, expected: str, kind: str) -> Files:
    if not LOCAL.fullmatch(expected) or not path.is_dir() or path.is_symlink():
        raise ValueError("Missing managed resource")
    data = {
        name: raw
        for name, raw in contents(path).items()
        if raw or not (path / name).is_dir()
    }
    if identifier(data) != expected:
        raise ValueError("Resource changed since import")
    if kind == "wallpaper":
        if (
            len(data) != 1
            or "wallpaper." + image(next(iter(data.values())), True) not in data
        ):
            raise ValueError("Invalid wallpaper directory")
    else:
        check_theme(data)
    return data


def install(source: Path, local: Path, kind: str) -> str:
    if kind == "wallpaper":
        raw = regular(source, importing=True)
        data = {"wallpaper." + image(raw, True): raw}
    else:
        data = theme(source)
    uid = identifier(data)
    local.mkdir(mode=0o700, exist_ok=True)
    if local.is_symlink():
        raise ValueError("Managed directory must not be a symlink")
    dest = local / uid
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=local) as tmp:
            stage = Path(tmp) / "assets"
            for name, blob in data.items():
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(blob)
            stage.rename(dest)
    verify(dest, uid, kind)
    return uid


def thumbnail(slug: str, layout: str) -> Path | None:
    if slug == "particle" and layout == "window":
        slug = "window"
    if re.fullmatch("[a-z0-9-]+", slug):
        path = Path(__file__).with_name("previews") / (slug + ".png")
        if path.is_file():
            return path
    return None
