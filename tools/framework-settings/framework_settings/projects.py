"""Bounded directory discovery, editor policy and launch. No shell evaluation."""

import hashlib
import json
import os
import shutil
import subprocess
from collections import deque
from itertools import islice
from pathlib import Path

from .model import Values
from .session import detached

LANGUAGES = {
    "go": ("GoLand", "goland", {"go.mod", "go.work"}, {".go"}),
    "rust": ("RustRover", "rust-rover", {"Cargo.toml"}, {".rs"}),
    "python": (
        "PyCharm",
        "pycharm",
        {"pyproject.toml", "requirements.txt", "setup.py"},
        {".py"},
    ),
    "web": (
        "WebStorm",
        "webstorm",
        {"package.json", "tsconfig.json"},
        {".js", ".ts", ".tsx", ".jsx"},
    ),
    "c": (
        "CLion",
        "clion",
        {"CMakeLists.txt", "meson.build", "compile_commands.json"},
        {".c", ".cpp", ".cc", ".hpp", ".h"},
    ),
}
SKIP = {
    "node_modules",
    "target",
    "dist",
    "out",
    "vendor",
    "__pycache__",
    "build",
    "result",
    "venv",
    "coverage",
    "zig-out",
}


def folder(path: Path) -> Path:
    path = path.expanduser().resolve(strict=True)
    if (
        not path.is_dir()
        or path == Path.home()
        or path == Path("/")
        or path in Path.home().parents
        or any(ord(c) < 32 for c in str(path))
    ):
        raise ValueError("Select a specific project or search folder")
    return path


def inspect(root: Path) -> tuple[set[str], list[Path], bool]:
    children = []
    names = set()
    with os.scandir(root) as files:
        for entry in islice(files, 512):
            if entry.is_symlink():
                continue
            if (
                entry.is_dir(follow_symlinks=False)
                and not entry.name.startswith(".")
                and entry.name not in SKIP
                and not entry.name.startswith("cmake-build")
            ):
                children.append(Path(entry.path))
            names.add(entry.name)
    suffixes = {Path(n).suffix for n in names}
    languages = {
        k
        for k, (_, _, markers, ext) in LANGUAGES.items()
        if markers & names or ext & suffixes
    }
    return (
        languages,
        children,
        bool(languages or names & {".git", "Makefile", "shell.nix"}),
    )


def discover(state: Values) -> dict[Path, set[str]]:
    result = {}
    queue: deque[tuple[Path, int]] = deque()
    for key, default in (
        ("recent", []),
        ("manual", []),
        ("roots", ["~/projects", "~/42"]),
    ):
        for path in state.get(key, default):
            try:
                root = Path(path).expanduser()
                if not root.is_symlink():
                    queue.append((folder(root), 0 if key == "roots" else -1))
            except (OSError, ValueError):
                continue
    visited = set()
    while queue and len(visited) < 400:
        root, depth = queue.popleft()
        if root in visited:
            continue
        visited.add(root)
        try:
            languages, children, project = inspect(root)
        except OSError:
            continue
        if project or depth < 0:
            result[root] = languages
        elif depth < 3:
            queue.extend((child, depth + 1) for child in sorted(children)[:100])
    return result


def available(prefs: Values) -> dict[str, str]:
    result = {"Neovim": "nvim"}
    for ide, program, _, _ in LANGUAGES.values():
        if prefs.get("editors." + ide.lower()) and shutil.which(program):
            result[ide] = program
    return result


def preferred(path: Path, languages: set[str], state: Values, prefs: Values) -> str:
    if choice := state.get("exceptions", {}).get(str(path)):
        return choice
    if len(languages) != 1:
        return "Choose editor"
    lang = next(iter(languages))
    value = prefs.get("editors." + lang, "Default")
    if value == "Default":
        value = prefs.get("editors.default", "Neovim")
    return LANGUAGES[lang][0] if value == "JetBrains" else value


def launch(path: Path, editor: str, load: bool = True) -> None:
    root = folder(path)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ZELLIJ", "NVIM"))}
    if load and (root / ".envrc").is_file():
        proc = subprocess.run(
            ["direnv", "export", "json"],
            env=env,
            cwd=root,
            capture_output=True,
            timeout=90,
            check=False,
        )
        if proc.returncode:
            raise ValueError(
                "direnv blocked or failed. Inspect .envrc before using direnv allow in this folder."
            )
        for k, v in json.loads(proc.stdout or b"{}").items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
    if editor == "nvim":
        name = "project-" + hashlib.sha256(os.fsencode(root)).hexdigest()[:16]
        detached(
            "kitty",
            "--directory",
            str(root),
            "zellij",
            "attach",
            "--create",
            name,
            "--",
            "nvim",
            ".",
            cwd=root,
            env=env,
        )
    else:
        detached(editor, str(root), cwd=root, env=env)
