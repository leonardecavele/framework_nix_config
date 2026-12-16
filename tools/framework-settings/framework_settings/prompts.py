"""User decisions required by hardware, projects and backup operations."""

from pathlib import Path
from typing import Protocol


class Prompts(Protocol):
    async def choose(self, title: str, items: dict[str, str]) -> str | None: ...
    async def review(
        self, title: str, body: str, confirm: str = "", prompt: str | None = None
    ) -> str | None: ...
    async def credentials(
        self, title: str, fields: dict[str, tuple[str, str]]
    ) -> dict[str, str] | None: ...
    async def folder(self, title: str) -> Path | None: ...
