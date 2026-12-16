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


def anchor_quick() -> None:
    # An output reconfiguration can temporarily interrupt Sway IPC.
    deadline = time.monotonic() + 8
    while True:
        try:
            tree = json.loads(run("swaymsg", "-rt", "get_tree"))
            for space in windows(tree):
                if space.get("type") != "workspace":
                    continue
                for node in space.get("floating_nodes", []):
                    if (
                        node.get("pid") == os.getpid()
                        and node.get("app_id") == "framework-quick"
                    ):
                        place_quick(space["rect"], node)
                        return
        except RuntimeError:
            if time.monotonic() >= deadline:
                raise
        if time.monotonic() >= deadline:
            raise RuntimeError("Quick settings could not be positioned on this output")
        time.sleep(0.1)


def place_quick(area: dict[str, int], node: dict[str, Any]) -> None:
    # Sway uses logical workspace coordinates, excluding the bar.
    panel = node["rect"]
    x = max(0, area["width"] - panel["width"] - 14)
    y = max(0, area["height"] - panel["height"] - 12)
    run("swaymsg", "-q", f"[con_id={int(node['id'])}] move position {x} px {y} px")


def toggle(args: list[str]) -> None:
    if len(args) != 1 or args[0] not in ("quick", "floating", "projects"):
        raise ValueError("Choose quick, projects or floating")
    name = args[0]
    identity = "framework-" + name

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
            target = f"[con_id={int(window['id'])}] "
            if window.get("focused"):
                action = "move scratchpad" if name == "floating" else "kill"
            elif window.get("visible"):
                action = "focus"
            else:
                action = (
                    "move container to workspace current, move position center, focus"
                )
                if name == "floating":
                    action += ", " + floating_geometry()
            run("swaymsg", "-q", target + action)
            return
        if name == "floating":
            child = detached(
                "kitty",
                "--class",
                identity,
                "--config",
                "/etc/framework/kitty/floating.conf",
            )
        else:
            child = detached("framework-settings", "--gui", "--page", name)
        # Keep the launch lock until Sway maps the window, including on cold VM starts.
        deadline = time.monotonic() + 60
        while child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.2)
            if find():
                return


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
    disks = json.loads(run("lsblk", "-Jpo", "PATH,TYPE,TRAN,RM,FSTYPE,MOUNTPOINTS"))[
        "blockdevices"
    ]
    result = {}
    for disk in disks:
        if disk["type"] != "disk" or disk["tran"] != "usb" or not disk["rm"]:
            continue
        parts = disk.get("children", [disk])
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
                result[op + " " + part["path"]] = (
                    op.title() + "   " + part["path"] + "   " + part["fstype"]
                )
        if not any(any(p["mountpoints"]) for p in parts):
            result["power-off " + disk["path"]] = "Eject   " + disk["path"]
    return result


def floating_geometry() -> str:
    from .local import active

    values = active()
    width, height = (
        int(values.get("terminal.float" + key, default))
        for key, default in (("Width", 86), ("Height", 82))
    )
    return f"resize set width {width} ppt height {height} ppt, move position center"
