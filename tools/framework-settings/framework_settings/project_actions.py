"""The two project pickers share discovery policy, confirmation and persistence."""

import asyncio
from copy import deepcopy
from pathlib import Path
from typing import Protocol

from . import projects
from .local import DesktopState
from .prompts import Prompts


class Picker(Prompts, Protocol):
    local: DesktopState
    editors: dict[str, str]

    def preferred(self, path: Path) -> str: ...


async def project_action(self: Picker, key: str, root: Path | None) -> bool:
    if self.local.error:
        raise ValueError(self.local.error)
    if key == "scan":
        return False
    # Keep cancelled choices and failed writes out of later actions.
    data = deepcopy(self.local.data)
    if key in ("add", "roots"):
        name = "roots" if key == "roots" else "manual"
        saved = data.setdefault(name, ["~/projects", "~/42"] if name == "roots" else [])
        remove = None
        if key == "roots":
            remove = await self.choose(
                "Search roots",
                {"add": "Add root"}
                | {str(i): "Remove   " + p for i, p in enumerate(saved)},
            )
            if remove is None:
                return False
        if remove and remove != "add":
            saved.pop(int(remove))
        else:
            folder = await self.folder("Choose directory")
            if not folder:
                return False
            path = str(projects.folder(folder))
            if path not in saved:
                saved.insert(0, path)
        self.local.save(data)
    else:
        if root is None:
            return False
        path = str(root)
        exceptions = data.setdefault("exceptions", {})
        if key == "forget":
            if not await self.review(
                "Forget project?",
                path
                + "\nRemove recent, manual and editor preferences. Files and automatic discovery are unchanged.",
                "Forget",
            ):
                return False
            exceptions.pop(path, None)
            for k in ("recent", "manual"):
                data[k] = [p for p in data.get(k, []) if p != path]
            self.local.save(data)
        else:
            choice = self.preferred(root)
            if key == "editor" or choice not in self.editors:
                options = {name: "Once   /   " + name for name in self.editors}
                options.update(
                    {
                        "save-" + name: "Always for this folder   /   " + name
                        for name in self.editors
                    }
                )
                answer = await self.choose(f"{root.name}   /   {choice}", options)
                if not answer:
                    return False
                choice = answer.removeprefix("save-")
                if answer.startswith("save-"):
                    exceptions[path] = choice
            try:
                await asyncio.to_thread(projects.launch, root, self.editors[choice])
            except ValueError as exc:
                if not await self.review(
                    "Project environment", str(exc), "Open without direnv"
                ):
                    return False
                await asyncio.to_thread(
                    projects.launch, root, self.editors[choice], False
                )
            data["recent"] = [path] + [p for p in data.get("recent", []) if p != path][
                :19
            ]
            self.local.save(data)
            return True
    return False
