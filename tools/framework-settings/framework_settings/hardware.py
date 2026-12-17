"""Discover devices at runtime. Never write firmware, a block device or sysfs."""

import asyncio
import json
import os
from pathlib import Path

from .local import active
from .prompts import Prompts
from .session import battery, query, run
from .storage import atomic, private

SUPPLIES = Path("/sys/class/power_supply")
UPOWER = "org.freedesktop.UPower"


def read(path: Path) -> str:
    try:
        return path.read_text().strip()
    except OSError:
        return "Unknown"


def alert(level: int, status: str, thresholds: list[int], previous: int) -> int:
    if status in ("Charging", "Full"):
        return 0
    if status != "Discharging":
        return previous
    reached = [n for n in thresholds if level <= n]
    return min(reached + ([previous] if previous else []), default=0)


def check() -> None:
    batteries = battery()
    if not batteries:
        return
    settings = active()
    levels = [settings["desktop.batteryWarning"], settings["desktop.batteryCritical"]]
    state = private(Path(os.environ["XDG_RUNTIME_DIR"]) / "framework-power") / "alerts"
    raw = state.read_bytes() if state.exists() else None
    seen = json.loads(raw or b"{}")
    for name, (status, level) in batteries.items():
        new = alert(level, status, levels, seen.get(name, 0))
        if new and new != seen.get(name):
            run(
                "notify-send",
                "-u",
                "critical" if new == levels[1] else "normal",
                "Battery",
                f"{name}   {level}% remaining",
            )
        seen[name] = new
    result = json.dumps(seen).encode()
    if result != raw:
        atomic(state, result, raw)


def charge() -> tuple[str, dict[str, str]]:
    report = []
    choices = {}
    for path in SUPPLIES.glob("*"):
        if (path / "online").exists():
            report.append(
                path.name
                + "   "
                + {"1": "Online", "0": "Offline"}.get(read(path / "online"), "Unknown")
            )
    for name, (status, level) in battery().items():
        report.append(
            f"{name}   {level}%   {status}   Charge limit   "
            + read(SUPPLIES / name / "charge_control_end_threshold")
        )
    report.append("Power profile   " + query("powerprofilesctl", "get"))
    for obj in query("upower", "-e").splitlines():
        if not obj.startswith("/org/freedesktop/UPower/devices/battery_"):
            continue
        command = ("busctl", "get-property", UPOWER, obj, UPOWER + ".Device")
        if query(*command, "ChargeThresholdSupported") == "b true":
            enabled = query(*command, "ChargeThresholdEnabled")
            if enabled in ("b true", "b false"):
                choices[obj] = "Disable" if enabled == "b true" else "Enable"
                report.append(
                    obj.rsplit("/", 1)[1]
                    + "   UPower limit   "
                    + ("On" if enabled == "b true" else "Off")
                )
    if not choices:
        report.append(
            "No verified UPower charge control. Check Battery Charge Limit in your model’s BIOS guide."
        )
    return "\n".join(report), choices


def sleep_info() -> tuple[str, dict[str, str]]:
    state = read(Path("/sys/power/state"))
    resume = read(Path("/sys/power/resume"))
    ram = next(
        (
            s
            for s in read(Path("/proc/meminfo")).splitlines()
            if s.startswith("MemTotal")
        ),
        "RAM unknown",
    )
    swaps = read(Path("/proc/swaps")).splitlines()[1:]
    secure = "Unknown"
    for var in Path("/sys/firmware/efi/efivars").glob("SecureBoot-*"):
        try:
            secure = {0: "Off", 1: "On"}.get(var.read_bytes()[4], "Unknown")
        except (OSError, IndexError):
            pass
    offset = read(Path("/sys/power/resume_offset"))
    report = [
        ram,
        "Kernel states   " + state,
        "Disk mode   " + read(Path("/sys/power/disk")),
        "Secure Boot   " + secure,
        "Kernel lockdown   " + read(Path("/sys/kernel/security/lockdown")),
        "Resume   " + resume + "   offset   " + offset,
        *swaps,
    ]
    supported = False
    for line in swaps:
        path, kind, *_ = line.split()
        if path.startswith("/dev/zram"):
            continue
        dev = (
            query("findmnt", "-no", "MAJ:MIN", "-T", path)
            if kind == "file"
            else query("lsblk", "-dnro", "MAJ:MIN", path)
        )
        if (
            resume == dev
            and resume not in ("0:0", "Unknown")
            and (kind != "file" or offset.isdigit() and int(offset) > 0)
        ):
            supported = True
    report.append(query("lsblk", "-o", "NAME,TYPE,FSTYPE,SIZE,MAJ:MIN"))
    report.append(
        "Verify swap capacity, persistent encryption keys, firmware support and resume after reboot. Never mount shared volumes in another OS while hibernated."
    )
    if not supported:
        report.append(
            "No matching active persistent swap and resume device. zram alone cannot resume."
        )
    actions = {}
    for op, title in (
        ("Hibernate", "Hibernate"),
        ("SuspendThenHibernate", "Suspend then hibernate"),
    ):
        result = query(
            "busctl",
            "call",
            "org.freedesktop.login1",
            "/org/freedesktop/login1",
            "org.freedesktop.login1.Manager",
            "Can" + op,
        )
        report.append(title + "   " + result)
        if result == 's "yes"' and supported and "disk" in state.split():
            actions["hibernate" if op == "Hibernate" else "suspend-then-hibernate"] = (
                title
            )
    return "\n".join(report), actions


def devices() -> str:
    inputs = json.loads(run("swaymsg", "-rt", "get_inputs"))
    names = [v["type"] + "   " + v["name"] for v in inputs]
    cameras = [read(p / "name") for p in Path("/sys/class/video4linux").glob("video*")]
    return "\n".join(
        names
        + [
            "Video devices   " + (", ".join(cameras) or "None"),
            query("brightnessctl", "-l"),
            query("wpctl", "status"),
        ]
    )


async def handle(panel: Prompts, key: str, embedded: bool) -> None:
    if key == "power":
        status, actions = await asyncio.to_thread(charge)
        if not await panel.review(
            "Battery & power", status, "Charge control" if actions else ""
        ):
            return
        device = await panel.choose(
            "UPower charge thresholds",
            {dev: op + "   " + dev.rsplit("/", 1)[1] for dev, op in actions.items()},
        )
        if device and await panel.review(
            "Apply manufacturer thresholds?",
            actions[device]
            + " charge limiting. Check the actual value again after restart.",
            "Apply",
        ):
            await asyncio.to_thread(
                run,
                "busctl",
                "call",
                UPOWER,
                device,
                UPOWER + ".Device",
                "EnableChargeThreshold",
                "b",
                "true" if actions[device] == "Enable" else "false",
                timeout=60,
            )
            await panel.review(
                "Reported charge state", (await asyncio.to_thread(charge))[0]
            )
    elif key == "sleep":
        body, choices = await asyncio.to_thread(sleep_info)
        if not await panel.review(
            "Hibernation readiness",
            body,
            "Sleep options" if choices and not embedded else "",
        ):
            return
        chosen = await panel.choose("Choose mode", choices)
        if chosen and await panel.review(
            choices[chosen],
            "Save your work. Do not start another OS until this session resumes.",
            "Lock and sleep",
        ):
            await asyncio.to_thread(
                run, "systemctl", "--user", "start", "swaylock.service"
            )
            await asyncio.to_thread(run, "systemctl", chosen)
    elif key == "input":
        await panel.review("Session devices", await asyncio.to_thread(devices))
    else:
        status = await asyncio.to_thread(
            query, "fwupdmgr", "get-devices", "--no-unreported-check"
        )
        if await panel.review("Firmware inventory", status, "Check cached updates"):
            await panel.review(
                "Firmware   /   cached metadata",
                await asyncio.to_thread(
                    query, "fwupdmgr", "get-updates", "--no-unreported-check"
                ),
            )


def unavailable_power():
    # Do not override inhibitors or guess missing logind capabilities.
    manager = (
        "busctl",
        "call",
        "org.freedesktop.login1",
        "/org/freedesktop/login1",
        "org.freedesktop.login1.Manager",
    )
    blocked = {}
    if (
        query(
            "systemctl",
            "--user",
            "show",
            "swaylock.service",
            "-p",
            "LoadState",
            "--value",
        )
        != "loaded"
    ):
        blocked["lock"] = "Session lock unavailable"
    inhibitors = query("busctl", "--json=short", *manager[1:], "ListInhibitors")

    try:
        held = {
            what
            for item in json.loads(inhibitors)["data"][0]
            if item[3] == "block"
            for what in item[0].split(":")
        }
    except (ValueError, TypeError, KeyError, IndexError):
        held = {"sleep", "shutdown"}
    for key, method in (
        ("suspend", "Suspend"),
        ("poweroff", "PowerOff"),
        ("reboot", "Reboot"),
    ):
        if query(*manager, "Can" + method) != 's "yes"':
            blocked[key] = "Unavailable or authorization required"
    if "hibernate" not in sleep_info()[1]:
        blocked["hibernate"] = (
            "Check persistent swap, resume and permission in Power & battery."
        )
    for action in ("suspend", "hibernate", "poweroff", "reboot"):
        if action in ("suspend", "hibernate") and (
            "sleep" in held or "lock" in blocked
        ):
            blocked[action] = "Sleep inhibited or session lock unavailable"
        if action in ("poweroff", "reboot") and "shutdown" in held:
            blocked[action] = "Shutdown inhibited or session manager unavailable"
    return blocked


def power_action(key):
    if (
        key not in {"lock", "suspend", "hibernate", "poweroff", "reboot"}
        or key in unavailable_power()
    ):
        raise ValueError("This action is no longer available.")
    if key in ("lock", "suspend", "hibernate"):
        run("systemctl", "--user", "start", "swaylock.service")
    if key != "lock":
        run("systemctl", "--check-inhibitors=yes", key, timeout=60)
