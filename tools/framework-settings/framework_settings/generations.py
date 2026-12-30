"""Read-only inventory by default. Only the opt-in system timer passes --weekly."""

import argparse
import fcntl
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

PROFILE = Path("/nix/var/nix/profiles/system")
MENU = Path("/boot/grub/grub.cfg")
SWITCH = Path("/run/nixos/switch-to-configuration.lock")
ESP = Path("/etc/framework/esp")
FSTAB = Path("/etc/fstab")


@dataclass(frozen=True)
class Inventory:
    targets: dict[int, Path]
    active: Path
    booted: Path
    scheduled: int
    visible: frozenset[int]

    def matching(self, target: Path) -> list[int]:
        return sorted(number for number, path in self.targets.items() if path == target)

    def candidates(self, count: int, rescue: int) -> list[int]:
        if count < 8 or rescue and rescue not in self.targets:
            raise ValueError("Check retention count and rescue generation")
        keep = (
            set(sorted(self.targets)[-count:]) | self.visible | {rescue, self.scheduled}
        )
        for target in (self.active, self.booted):
            matches = self.matching(target)
            if not matches:
                raise ValueError("Active or booted system outside the profile")
            keep.update(matches)
        return sorted(self.targets.keys() - keep)

    def report(self, count: int, rescue: int) -> str:
        candidates = self.candidates(count, rescue)
        return "\n".join(
            [
                f"Active   {self.matching(self.active)}",
                f"Booted   {self.matching(self.booted)}",
                f"Next NixOS   {self.scheduled}",
                f"GRUB   {sorted(self.visible)}",
                f"Rescue   {rescue or 'None'}",
                f"Protected   {sorted(self.targets.keys() - set(candidates))}",
                f"Cleanup candidates   {candidates}",
            ]
        )


def inspect(
    profile: Path = PROFILE,
    menu: Path = MENU,
    run: Path = Path("/run"),
    store: Path = Path("/nix/store"),
) -> Inventory:
    targets = {}
    for link in profile.parent.glob(profile.name + "-*-link"):
        match = re.fullmatch(re.escape(profile.name) + r"-([1-9]\d*)-link", link.name)
        target = link.resolve(strict=True)
        if (
            not match
            or not link.is_symlink()
            or target.parent != store
            or not (target / "init").is_file()
            or not (target / "bin/switch-to-configuration").is_file()
        ):
            raise ValueError("Unverifiable generation link")
        targets[int(match[1])] = target
    pending = profile.readlink()
    match = re.fullmatch(re.escape(profile.name) + r"-([1-9]\d*)-link", pending.name)
    if (
        not match
        or int(match[1]) not in targets
        or targets[int(match[1])] != profile.resolve(strict=True)
    ):
        raise ValueError("Invalid next system profile")
    scheduled = int(match[1])
    visible = set()
    seen_default = False
    text = menu.read_text()
    entries = re.split(r"(?m)^[ \t]*menuentry\b", text)[1:]
    for entry in entries:
        title = re.match(r'[ \t]+"([^"\n]+)"', entry)
        if not title:
            raise ValueError("Unrecognized boot menu entry")
        name = title[1]
        init = re.findall(r"\binit=([^\s]+)", entry)
        if name == "Windows 11" and not init and 'chainloader "$windows_efi"' in entry:
            continue
        old = re.match(r"^#(\d+)\b", name)
        if old:
            number = int(old[1])
        elif name in ("NixOS", "NixOS — Current generation"):
            number = scheduled
            if seen_default:
                raise ValueError("Duplicate default entry")
            seen_default = True
        else:
            raise ValueError("Unrecognized boot menu entry")
        if number not in targets or init != [
            str((targets[number] / "init").resolve(strict=True))
        ]:
            raise ValueError(
                "GRUB differs from the profile. Rebuild and check the menu."
            )
        visible.add(number)
    if not seen_default or len(visible) < min(2, len(targets)):
        raise ValueError("Missing or incomplete boot menu")
    return Inventory(
        targets,
        (run / "current-system").resolve(strict=True),
        (run / "booted-system").resolve(strict=True),
        scheduled,
        frozenset(visible),
    )


def rebuilding() -> bool:
    for proc in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = proc.read_bytes().split(b"\0")[:3]
        except FileNotFoundError:
            continue
        if any(
            b"nixos-rebuild" in name or b"switch-to-configuration" in name
            for name in args
        ):
            return True
    return False


def check_mounts(esp_file: Path | None = None) -> Path:
    """Check the target system's EFI path against the host's current mounts."""
    esp = (esp_file or ESP).read_text().strip()
    if esp not in {"/boot", "/boot/efi"} or not os.path.ismount(esp):
        raise ValueError(
            "The EFI partition is not mounted at /boot or /boot/efi. Check the configured boot mount."
        )
    if esp_file is not None and esp != ESP.read_text().strip():
        raise ValueError(
            "EFI mount changed. Check /etc/nixos/configuration.nix and the active /etc/framework/esp before deploying."
        )
    # With a nested ESP, GRUB may live on the root filesystem or a separate /boot.
    if esp == "/boot/efi":
        for line in FSTAB.read_text().splitlines():
            fields = line.partition("#")[0].split()
            if fields[1:2] == ["/boot"] and not os.path.ismount("/boot"):
                raise ValueError("Check the separate boot partition")
    return Path(esp)


def weekly(count: int, rescue: int) -> None:
    if os.geteuid() != 0:
        raise ValueError("Root required")
    check_mounts()
    with SWITCH.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        snapshot = inspect()
        numbers = snapshot.candidates(count, rescue)
        if not numbers:
            return
        if rebuilding():
            raise ValueError("Rebuild in progress")
        command = [
            "nix-env",
            "--profile",
            str(PROFILE),
            "--delete-generations",
            *map(str, numbers),
        ]
        subprocess.run([*command, "--dry-run"], check=True, timeout=15)
        # Check Nix's profile lock without holding it across nix-env's own lock.
        with PROFILE.with_suffix(".lock").open("a") as file:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            check_mounts()
            if (
                os.fstat(file.fileno()).st_nlink != 1
                or rebuilding()
                or inspect() != snapshot
            ):
                raise ValueError("Concurrent change, leaving generations untouched")
        subprocess.run(command, check=True, timeout=30)
        inspect().candidates(count, rescue)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weekly", action="store_true")
    parser.add_argument("--preview", type=int, nargs=2, metavar=("COUNT", "RESCUE"))
    args = parser.parse_args()
    settings = json.loads(Path("/etc/framework/settings.json").read_text())["values"]
    count, rescue = args.preview or (settings["system.keep"], settings["system.rescue"])
    if args.weekly:
        if args.preview or not settings["system.retention"]:
            raise ValueError("Weekly policy disabled")
        weekly(count, rescue)
    else:
        print(inspect().report(count, rescue))


if __name__ == "__main__":
    main()
