"""Disposable directories only. Exercise the migration separately from the IDE UI."""

import json
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import pytest
from framework_settings import jetbrains


@pytest.fixture
def ide(tmp_path, monkeypatch):
    for key in (
        "IDEA_PROPERTIES",
        "WEBIDE_PROPERTIES",
        "WEBIDE_VM_OPTIONS",
        "_JAVA_OPTIONS",
        "JDK_JAVA_OPTIONS",
        "JAVA_TOOL_OPTIONS",
    ):
        monkeypatch.delenv(key, raising=False)
    for name in ("config", "state", "cache"):
        monkeypatch.setenv("XDG_" + name.upper() + "_HOME", str(tmp_path / name))
    product = tmp_path / "package" / "webstorm"
    lib = product / "lib"
    lib.mkdir(parents=True)
    (product / "product-info.json").write_text(
        json.dumps(
            {
                "dataDirectoryName": "WebStorm2026.3",
                "envVarBaseName": "WEBIDE",
                "buildNumber": "263.7307.348",
            }
        )
    )
    with ZipFile(lib / "intellij.platform.ide.impl.jar", "w") as jar:
        jar.writestr(
            "intellij.platform.ide.impl.xml",
            '<root><themeProvider id="Islands Light" path="/theme.json"/></root>',
        )
    with ZipFile(lib / "intellij.platform.resources.jar", "w") as jar:
        jar.writestr("theme.json", '{"editorScheme":"Light"}')
    return product.parent, tmp_path / "config/JetBrains/WebStorm2026.3/options"


def test_first_run_second_launch_and_upgrade(ide):
    package, options = ide
    assert "ready" in jetbrains.prepare(package)
    assert ET.parse(options / "laf.xml").find("component/laf").attrib == {
        "themeId": "Islands Light"
    }
    assert (
        ET.parse(options / "colors.scheme.xml")
        .find("component/global_color_scheme")
        .get("name")
        == "Light"
    )
    for file in ("editor-font.xml", "console-font.xml"):
        assert (
            ET.parse(options / file).find(".//option[@name='FONT_FAMILY']").get("value")
            == "Cascadia Mono"
        )
    changed = options / "laf.xml"
    changed.write_text(
        '<application><component name="LafManager"><laf themeId="Islands Dark" /></component></application>'
    )
    before = changed.stat()
    assert jetbrains.prepare(package) == "Already initialized"
    assert changed.stat() == before
    info = package / "webstorm/product-info.json"
    info.write_text(
        info.read_text().replace("2026.3", "2027.1").replace("263.7307", "271.1234")
    )
    assert jetbrains.prepare(package).startswith("Skipped")
    assert not (options.parents[1] / "WebStorm2027.1").exists()
    assert changed.stat() == before


def test_dark_in_use_then_closed_and_backed_up(ide, tmp_path):
    package, options = ide
    options.mkdir(parents=True)
    raw = b'<application><component name="LafManager" autodetect="true"><laf themeId="Islands Dark"/><other/></component><component name="Other" /></application>'
    file = options / "laf.xml"
    file.write_bytes(raw)
    lock = options.parent / ".lock"
    lock.touch()
    assert jetbrains.prepare(package).startswith("Deferred")
    assert file.read_bytes() == raw
    lock.unlink()
    assert "ready" in jetbrains.prepare(package)
    assert "autodetect" not in file.read_text()
    assert b"Islands Light" in file.read_bytes()
    assert ET.parse(file).find("component/other") is not None
    assert ET.parse(file).find("component[@name='Other']") is not None
    (backup,) = (tmp_path / "state").rglob("laf.xml")
    assert backup.read_bytes() == raw and backup.stat().st_mode & 0o077 == 0
    file.write_bytes(raw)
    assert "ready" in jetbrains.prepare(package, reapply=True)
    assert len(list((tmp_path / "state").rglob("laf.xml"))) == 2


def test_abstain_before_any_write(ide, tmp_path, monkeypatch):
    package, options = ide
    options.mkdir(parents=True)
    failure = options / "console-font.xml"
    failure.write_bytes(b"<unknown/>")
    assert jetbrains.prepare(package).startswith("Skipped")
    assert not (options / "laf.xml").exists()
    failure.unlink()
    failure.symlink_to(tmp_path / "private")
    assert jetbrains.prepare(package).startswith("Skipped")
    assert not (options / "laf.xml").exists()
    failure.unlink()
    monkeypatch.setenv("WEBIDE_PROPERTIES", "custom")
    assert jetbrains.prepare(package).startswith("Skipped")
    assert not list(options.iterdir())
