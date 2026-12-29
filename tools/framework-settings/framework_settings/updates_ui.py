"""Terminal view of the local update status. Deployment owns all decisions."""

from typing import ClassVar

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import Vertical, VerticalScroll
from textual.widgets import Static
from textual.widgets.option_list import Option

from .deployment import Deployment
from .dialogs import List
from .update_view import TITLES, primary
from .updates import UpdateStatus

LABELS = {
    "review": ("Review for next boot…", "Inspect the build before deciding."),
    "prepare": ("Check & prepare", "Build and test without installing."),
    "report": ("View or export report…", "Free space, last backup and cleanup policy."),
    "logs": ("Previous operations", "Read the private build logs."),
    "backups": ("Backups", "Encrypted backups and restore points."),
    "system": ("Maintenance & recovery", "Schedule, storage and previous generations."),
}


class Updates(Vertical):
    BINDINGS: ClassVar[list[BindingType]] = [("f5", "local_status", "Refresh")]

    def __init__(self, deployment: Deployment):
        super().__init__()
        self.deployment = deployment
        self.status: UpdateStatus | None = None
        self.layout_key = None

    def compose(self) -> ComposeResult:
        yield Static(id="update-state", classes="legend", markup=False)
        with VerticalScroll(id="update-info"):
            yield Static(id="update-message", markup=False)
            yield Static(id="update-versions", markup=False)
            yield Static(id="update-details", markup=False)
        yield List(id="update-actions", markup=False)

    def on_mount(self) -> None:
        self.set_interval(5, self.show_status)

    def action_local_status(self) -> None:
        self.show_status()

    def show_status(self) -> None:
        if not self.display or not self.screen.is_current:
            return
        try:
            status = self.deployment.updates.status()
        except (OSError, RuntimeError, ValueError) as error:
            status = UpdateStatus("unavailable", message=str(error))
        session = self.deployment.s
        embedded = self.deployment.ops.embedded
        action = primary(status, session, embedded)
        wide = self.app.size.width >= 76
        layout_key = (action, wide, session.saved != session.values)
        if status == self.status and layout_key == self.layout_key:
            return
        if status != self.status:
            self.query_one("#update-info", VerticalScroll).scroll_home(animate=False)
        self.status = status
        self.layout_key = layout_key
        self.summary(status)
        self.actions(status, action, wide)

    def summary(self, status: UpdateStatus) -> None:
        session = self.deployment.s
        self.query_one("#update-state", Static).update(
            Text(
                TITLES.get(status.state, "Update status unavailable"),
                no_wrap=True,
                overflow="ellipsis",
            )
        )
        self.query_one("#update-message", Static).update(status.message)
        label = "Next boot" if status.state == "pending" else "Candidate"
        automatic = (session.active or {}).get("system.autoPrepare")
        versions = (
            f"Running       {status.current or 'Unknown'}\n"
            f"{label:<14}{status.candidate or '—'}\n"
            f"Last check    {status.checked or 'No record'}"
        )
        if automatic is not None:
            versions += "\nPreparation   " + (
                "Weekly on AC power" if automatic else "Manual"
            )
        self.query_one("#update-versions", Static).update(versions)
        note = ""
        if session.readonly:
            note = "Read only. Open Framework Config to prepare or install updates."
        elif session.saved != session.values:
            note = "Review your unsaved preferences first."
        elif self.deployment.ops.embedded:
            note = "Use standalone Framework Config to install a prepared update."
        details = status.details if status.state in ("ready", "pending") else ""
        self.query_one("#update-details", Static).update(
            "\n\n".join(filter(None, (note, details)))
        )

    def actions(self, status: UpdateStatus, action: str, wide: bool) -> None:
        actions = [action, "report"] if action else ["report"]
        if status.state in ("blocked", "failed", "stale"):
            actions.append("logs")
        actions.extend(("backups", "system"))
        rows = self.query_one(List)
        previous = rows.highlighted_option
        options = []
        for key in actions:
            label, description = LABELS[key]
            if key == "report" and self.deployment.s.readonly:
                label = "View report"
            line = f"{label:<27}{description}" if wide else label
            options.append(
                Option(Text(line, no_wrap=True, overflow="ellipsis"), id=key)
            )
        rows.clear_options().add_options(options)
        # A background check must never turn Enter on another action into Install.
        if previous:
            rows.highlighted = actions.index(
                previous.id if previous.id in actions else "report"
            )
        else:
            rows.highlighted = 0

    async def perform(self, action: str) -> None:
        if action == "report":
            await self.deployment.update_report()
        elif self.status and action == primary(
            self.status, self.deployment.s, self.deployment.ops.embedded
        ):
            if action == "prepare":
                await self.deployment.prepare_update()
            elif action == "review":
                await self.deployment.install_update(self.status)
