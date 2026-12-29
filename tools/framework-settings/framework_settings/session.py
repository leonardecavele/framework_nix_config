"""Small bounded queries and explicit session actions. Never call a shell."""

import fcntl
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any


def run(*argv: str, timeout: int = 5, capture: bool = True) -> str:
    try:
        proc = subprocess.run(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            text=True,
            errors="replace",
            timeout=timeout,
            env={**os.environ, "LC_ALL": "C"},
        )
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError(f"{argv[0]} unavailable or timed out") from None
    if proc.returncode:
        raise RuntimeError(
            f"{argv[0]} failed. Check the device, permission and session service."
        )
    return (proc.stdout or "").strip()


def query(*argv: str) -> str:
    try:
        return run(*argv, timeout=2)
    except RuntimeError:
        return "Unavailable"


def detached(
    *args: str, cwd: Path | None = None, env: dict[str, str] | None = None
) -> subprocess.Popen[bytes]:
    return subprocess.Popen(
        args,
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=cwd,
        env=env,
    )


def windows(tree: dict[str, Any]):
    yield tree
    for node in tree.get("nodes", []) + tree.get("floating_nodes", []):
        yield from windows(node)


def toggle(args: list[str]) -> None:
    if args != ["floating"]:
        raise ValueError("Expected floating")
    identity = "framework-floating"

    def find():
        return next(
            (
                w
                for w in windows(json.loads(run("swaymsg", "-rt", "get_tree")))
                if w.get("app_id") == identity
            ),
            None,
        )

    with (Path(os.environ["XDG_RUNTIME_DIR"]) / identity).open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        window = find()
        if window:
            action = "focus"
            if window.get("focused"):
                action = "move scratchpad"
            elif not window.get("visible"):
                action = "move container to workspace current, focus"
            run("swaymsg", "-q", f"[con_id={int(window['id'])}] " + action)
            return
        child = detached(
            "kitty",
            "--class",
            identity,
            "--config",
            "/etc/framework/kitty/floating.conf",
        )
        deadline = time.monotonic() + 60
        while child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.2)
            try:
                if find():
                    return
            except RuntimeError:
                # Keep the launch lock if a busy compositor misses a single reply.
                if time.monotonic() >= deadline:
                    raise


def battery(root: Path = Path("/sys/class/power_supply")) -> dict[str, tuple[str, int]]:
    values = {}
    for device in root.glob("*"):
        try:
            if (device / "type").read_text().strip() == "Battery":
                values[device.name] = (
                    (device / "status").read_text().strip(),
                    int((device / "capacity").read_text()),
                )
        except (OSError, ValueError):
            continue
    return values


def volume(device: str) -> str:
    value = query("wpctl", "get-volume", device)
    level, separator, state = value.removeprefix("Volume: ").partition(" ")
    try:
        return f"{float(level):.0%}{separator}{state}"
    except ValueError:
        return "Unavailable"


def snapshot() -> dict[str, str]:
    bright = query("brightnessctl", "-c", "backlight", "-m").split(",")
    wifi = query("nmcli", "-t", "-f", "TYPE,STATE,CONNECTION", "device")
    blue = query("bluetoothctl", "show")
    return {
        "power": ", ".join(f"{n}% {state}" for state, n in battery().values())
        or "No battery",
        "profile": query("powerprofilesctl", "get"),
        "network": next(
            (
                v.split(":", 2)[2] or "Disconnected"
                for v in wifi.splitlines()
                if v.startswith("wifi:")
            ),
            "No Wi-Fi",
        ),
        "bluetooth": next(
            (line.strip() for line in blue.splitlines() if "Powered:" in line),
            "No controller",
        ),
        "audio": volume("@DEFAULT_AUDIO_SINK@"),
        "microphone": volume("@DEFAULT_AUDIO_SOURCE@"),
        "brightness": bright[3] if len(bright) > 3 else "No backlight",
    }


def removable() -> dict[str, str]:
    # PATH without NAME otherwise flattens partitions into unrelated top-level rows.
    columns = "PATH,TYPE,TRAN,RM,FSTYPE,MOUNTPOINTS,DISK-SEQ"
    disks = json.loads(run("lsblk", "--tree", "-Jpo", columns))["blockdevices"]
    result = {}
    for disk in disks:
        if disk["type"] != "disk" or disk["tran"] != "usb" or not disk["rm"]:
            continue
        # A reconnected drive can reuse the same /dev path between prompts.
        sequence = disk.get("disk-seq")
        if type(sequence) is not int or sequence <= 0:
            continue
        parts = disk.get("children")
        if parts and (
            any(disk["mountpoints"]) or any(p["type"] != "part" for p in parts)
        ):
            continue
        parts = parts or [disk]
        if any(
            part.get("children")
            or any(
                p and not p.startswith(("/run/media/", "/media/"))
                for p in part["mountpoints"]
            )
            for part in parts
        ):
            continue
        for part in parts:
            if part["fstype"] and part["fstype"] not in ("swap", "crypto_LUKS"):
                op = "unmount" if any(part["mountpoints"]) else "mount"
                result[f"{sequence} {op} {part['path']}"] = (
                    op.title() + "   " + part["path"] + "   " + part["fstype"]
                )
        if not any(any(p["mountpoints"]) for p in parts):
            result[f"{sequence} power-off {disk['path']}"] = "Eject   " + disk["path"]
    return result
