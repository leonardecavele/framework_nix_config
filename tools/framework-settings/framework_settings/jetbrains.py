"""Seed only verified IntelliJ Platform appearance components, once per profile."""

import fcntl
import json
import os
import re
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from .resources import regular
from .storage import LIMIT, atomic, private

PACKAGES = Path("/etc/framework/editors.json")
COMPONENTS = {
    "laf.xml": "LafManager",
    "colors.scheme.xml": "EditorColorsManagerImpl",
    "editor-font.xml": "DefaultFont",
    "console-font.xml": "ConsoleFont",
}


def installed() -> dict[str, Path]:
    return {name: Path(root) for name, root in json.loads(PACKAGES.read_text()).items()}


def profile(package: Path) -> tuple[str, str, Path]:
    (metadata,) = package.glob("*/product-info.json")
    product = json.loads(metadata.read_text())
    name, env = product["dataDirectoryName"], product["envVarBaseName"]
    if not (
        re.fullmatch(r"[a-zA-Z]+\d{4}\.\d+", name)
        and re.fullmatch("[A-Z]+", env)
        and product["buildNumber"].startswith("263.7307.")
    ):
        raise ValueError("Unverified platform release")
    return name, env, metadata.parent / "lib"


def check_theme(lib: Path) -> None:
    with ZipFile(lib / "intellij.platform.ide.impl.jar") as impl:
        descriptor = ET.fromstring(impl.read("intellij.platform.ide.impl.xml"))
        provider = descriptor.find(".//themeProvider[@id='Islands Light']")
        if provider is None:
            raise ValueError("Missing theme")
        path = provider.attrib["path"].lstrip("/")
    with ZipFile(lib / "intellij.platform.resources.jar") as resources:
        if not re.search(rb'"editorScheme"\s*:\s*"Light"', resources.read(path)):
            raise ValueError("Unknown editor scheme")


def element(parent: ET.Element, tag: str, **attrs: str) -> ET.Element:
    matches = [
        e for e in parent.findall(tag) if all(e.get(k) == v for k, v in attrs.items())
    ]
    if len(matches) > 1:
        raise ValueError("Ambiguous settings")
    return matches[0] if matches else ET.SubElement(parent, tag, attrs)


def merge(filename: str, raw: bytes | None) -> bytes:
    if raw is None:
        root = ET.Element("application")
    else:
        text = raw.decode("utf-8")
        if "<!" in text or "<?" in text.lstrip().removeprefix(
            '<?xml version="1.0" encoding="UTF-8"?>'
        ):
            raise ValueError("Unsupported XML")
        root = ET.fromstring(text)
        if root.tag != "application" or any(n.tag != "component" for n in root):
            raise ValueError("Unknown profile format")
    part = element(root, "component", name=COMPONENTS[filename])
    if filename == "laf.xml":
        part.attrib.pop("autodetect", None)
        laf = element(part, "laf")
        if set(laf.attrib) - {"themeId"} or len(laf):
            raise ValueError("Legacy theme selection")
        laf.set("themeId", "Islands Light")
    elif filename == "colors.scheme.xml":
        element(part, "global_color_scheme").set("name", "Light")
    else:
        fields = {
            "FONT_FAMILY": "Cascadia Mono",
            "FONT_SIZE": "18",
            "FONT_SIZE_2D": "18.0",
            "FONT_SCALE": "1.0",
        }
        if filename == "console-font.xml":
            fields["USE_EDITOR_FONT"] = "false"
        version = element(part, "option", name="VERSION")
        if version.get("value", "1") != "1":
            raise ValueError("Unknown font schema")
        version.set("value", "1")
        for key, value in fields.items():
            element(part, "option", name=key).set("value", value)
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8") + b"\n"


def safe(path: Path) -> None:
    if path.is_symlink() or (
        path.exists()
        and (path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o022)
    ):
        raise ValueError("Unexpected owner or permissions")


def migrate(package: Path, *, reapply: bool = False) -> str:
    name, env, lib = profile(package)
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
    home = base / "JetBrains" / name
    options = home / "options"
    history = state / "framework" / "jetbrains" / name
    if history.joinpath("initialized").exists() and not reapply:
        return "Already initialized"
    for folder in (
        base,
        home.parent,
        home,
        options,
        state,
        state / "framework",
        history.parent,
        history,
    ):
        if not folder.is_absolute():
            raise ValueError("Relative XDG path")
        safe(folder)
    if (
        any(
            os.getenv(key)
            for key in (
                env + "_PROPERTIES",
                env + "_VM_OPTIONS",
                "IDEA_PROPERTIES",
                "JAVA_TOOL_OPTIONS",
                "JDK_JAVA_OPTIONS",
                "_JAVA_OPTIONS",
            )
        )
        or (home / "idea.properties").exists()
    ):
        raise ValueError("Custom profile path")
    for vm in home.glob("*.vmoptions"):
        if b"-Didea." in regular(vm, LIMIT):
            raise ValueError("Custom paths")
    check_theme(lib)
    private(history)
    locks = [home / ".lock", cache / "JetBrains" / name / ".port"]
    with (history / "migration.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        marker = history / "initialized"
        if marker.exists() and not reapply:
            return "Already initialized"
        if any(os.path.lexists(p) for p in locks):
            return "Deferred until the next launch with the IDE closed"
        changes = {}
        for file in COMPONENTS:
            path = options / file
            safe(path)
            old = regular(path, LIMIT, importing=True) if path.exists() else None
            new = merge(file, old)
            if new != old:
                changes[path] = (old, new)
        if changes:
            backup = Path(tempfile.mkdtemp(prefix="before-", dir=history))
            missing = []
            for path, (old, _) in changes.items():
                if old is not None:
                    atomic(backup / path.name, old)
                else:
                    missing.append(path.name)
            atomic(backup / "created.json", json.dumps(missing).encode())
            options.mkdir(mode=0o700, parents=True, exist_ok=True)
            for path, (old, new) in changes.items():
                if any(os.path.lexists(p) for p in locks):
                    return "Interrupted by IDE launch. Retry with the IDE closed."
                atomic(path, new, old)
        if not marker.exists():
            atomic(marker, b"1\n")
        return "Light appearance ready" if changes else "Already light"


def prepare(package: Path, *, reapply: bool = False) -> str:
    try:
        return migrate(package, reapply=reapply)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        ET.ParseError,
        BadZipFile,
    ):
        return "Skipped. Check profile path, permissions and IDE version in Config → Editors."
