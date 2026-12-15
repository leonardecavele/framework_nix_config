"""Read-only checks. Activation and rollback always use the existing deployment flow."""

import re
import shutil
import subprocess
from pathlib import Path

from . import generations as g
from .backup import stamp
from .local import Local, active
from .model import Values
from .session import query, run


def preview(values: Values, privileged: bool = False) -> str:
    count, rescue = values["system.keep"], values["system.rescue"]
    if not privileged:
        return g.inspect().report(count, rescue)
    proc = subprocess.run(
        [
            "sudo",
            "-n",
            "--",
            "/run/current-system/sw/bin/framework-generations",
            "--preview",
            str(count),
            str(rescue),
        ],
        capture_output=True,
        check=False,
        text=True,
        timeout=20,
    )
    if proc.returncode:
        raise ValueError(
            "Cannot verify the menu or profile. Install the preview utility first and check the rescue number."
        )
    return proc.stdout


def system() -> str:
    release = Path("/etc/framework/release")
    expected, actual = (
        release.read_text().splitlines() if release.exists() else ("Unknown", "Unknown")
    )
    lines = [f"Expected Nixpkgs   {expected}", f"Running build   {actual}"]
    for title, path in (
        ("Active", Path("/run/current-system")),
        ("Booted", Path("/run/booted-system")),
        ("Next NixOS", g.PROFILE),
    ):
        matches = [
            p.name
            for p in g.PROFILE.parent.glob("system-*-link")
            if path.exists() and p.resolve() == path.resolve()
        ]
        lines.append(title + "   " + (", ".join(matches) or "Unknown"))
    for path in ("/boot", "/nix"):
        result = (
            f"{shutil.disk_usage(path).free / 2**30:.2f} GiB free"
            if Path(path).exists() and (path != "/boot" or Path(path).is_mount())
            else "Not mounted"
        )
        lines.append(path + "   " + result)
    lines.append(
        "Last GC service exit   "
        + (
            query(
                "systemctl",
                "show",
                "nix-gc.service",
                "-p",
                "ExecMainExitTimestamp",
                "--value",
            )
            or "Unknown this boot"
        )
    )
    lines.append("Last backup   " + stamp(Local("backup").data.get("success", 0)))
    for title, args in (("System", []), ("User", ["--user"])):
        lines.append(
            title
            + " failures   "
            + (
                query(
                    "systemctl",
                    *args,
                    "--failed",
                    "--no-legend",
                    "--plain",
                    "--no-pager",
                )
                or "None"
            )
        )
    return "\n".join(lines)


def details(key: str) -> str:
    if key == "generations":
        try:
            return preview(active())
        except (ValueError, OSError, KeyError) as exc:
            return f"Cleanup not verified. {exc}\nRun sudo framework-generations to inspect a protected boot partition."
    if key == "caches":
        return run("du", "-xhd1", str(Path.home() / ".cache"), timeout=60)
    if key == "updates":
        expected = Path("/etc/framework/release").read_text().splitlines()[0]
        if not re.fullmatch(r"\d\d\.\d\d\.\d+\.[0-9a-f]+", expected):
            raise ValueError("Check release pin")
        revision = run(
            "curl",
            "-fsSL",
            "--proto",
            "=https",
            "--max-time",
            "12",
            "https://channels.nixos.org/nixos-" + expected[:5] + "/git-revision",
            timeout=15,
        )
        if not re.fullmatch("[0-9a-f]{40}", revision):
            raise ValueError("Invalid channel response")
        return f"Expected   {expected}\nStable   {revision}\n" + (
            "Same revision."
            if revision.startswith(expected.split(".")[-1])
            else "Different revision. Review the release before updating nixpkgs-channel. No channel has been changed."
        )
    return system()
