"""Framework Update. Opening or refreshing this page only reads local status."""

from .gtk_window import GLib, Gtk, box, button, clear, icon, label, link
from .update_view import ACTIVE, TITLES, primary


def matches(query):
    terms = "framework updates nixos upgrade stable release nixpkgs maintenance"
    return all(word in terms for word in query.casefold().split())


def entry(open_updates):
    return link(
        "Framework Update",
        open_updates,
        "RefreshCcw",
        "Check for stable NixOS updates and review the next boot.",
    )


def draw(view):
    view.heading.set_text("Framework Update")
    view.heading.set_tooltip_text("Framework Update")
    pane = box(vertical=True, gap=10)
    previous = None
    timer = 0

    def refresh(*_):
        nonlocal previous
        if view.busy:
            return True
        try:
            status = view.deployment.updates.status()
        except (ValueError, OSError, RuntimeError) as error:
            status = str(error)
        if status != previous:
            previous = status
            if not view.s.readonly and view.s.values == view.s.saved:
                view.status.set_text("Nothing restarts automatically.")
            clear(pane)
            if isinstance(status, str):
                pane.append(label("Update status unavailable", "error"))
                pane.append(label(status, "copy", True, True))
                pane.append(button("Retry", view.draw))
            else:
                render(view, pane, status)
        return True

    def start(*_):
        nonlocal timer
        refresh()
        # Also notice an independently started job. No network request or
        # timer survives navigation, hiding Config or closing the window.
        timer = GLib.timeout_add_seconds(5, refresh)

    def stop(*_):
        nonlocal timer
        if timer:
            GLib.source_remove(timer)
            timer = 0

    pane.connect("map", start)
    pane.connect("unmap", stop)
    view.body.append(pane)


def render(view, pane, status):
    state = status.state
    choice = primary(status, view.s, view.ops.embedded)
    header = box(vertical=True, gap=10, style="update-summary")
    emblem = icon(
        "Check"
        if state in ("ready", "current")
        else "Clock3"
        if state == "pending"
        else "RefreshCcw"
    )
    emblem.set_pixel_size(28)
    emblem.set_valign(Gtk.Align.CENTER)
    emblem.add_css_class("emblem")
    headline = label(
        TITLES.get(state, "Status unavailable"), "update-title", True, True
    )
    if state in ("failed", "blocked", "stale"):
        headline.add_css_class("error" if state == "failed" else "warning")
    header.append(
        box(
            emblem,
            box(
                headline,
                label(status.message, "copy", True, True),
                vertical=True,
                gap=5,
            ),
            gap=16,
        )
    )
    if state in ACTIVE:
        progress = Gtk.Spinner(spinning=True)
        header.append(
            box(progress, label("Status refreshes automatically.", "muted", True))
        )
    elif view.s.readonly:
        header.append(
            label(
                "Read only   ·   Open a writable checkout to prepare an update.",
                "muted",
                True,
                True,
            )
        )
    elif view.s.values != view.s.saved:
        header.append(
            box(
                label("Review your unsaved preferences first.", "muted", True, True),
                button("Review draft", lambda: view.go("overview")),
            )
        )
    elif choice:
        if choice == "review":
            action = button(
                "Review update",
                lambda: view.task(
                    lambda: view.deployment.install_update(status), view.updated
                ),
                "primary",
            )
            note = "Schedule for next boot only after approval."
        else:
            action = button(
                "Check & prepare",
                lambda: view.task(view.deployment.prepare_update, view.updated),
                "primary",
            )
            note = "Build and test without installing."
        header.append(box(label(note, "muted", True, True), action))
    elif status.ready and view.ops.embedded:
        header.append(
            label(
                "Open standalone Framework Config to install this update.",
                "muted",
                True,
                True,
            )
        )
    pane.append(header)

    pane.append(
        box(
            label("Release details", "section", True),
            button("", view.draw, "flat", "RefreshCcw", "Refresh local status   F5"),
        )
    )
    facts = box(vertical=True, gap=9, style="card")
    for title, value in (
        ("Running", status.current),
        ("Next boot" if state == "pending" else "Candidate", status.candidate),
        ("Last check", status.checked or "No record"),
    ):
        if value:
            text = label(value, "strong", True, True)
            text.set_selectable(True)
            text.set_xalign(1)
            facts.append(box(label(title, "muted"), text))
    pane.append(facts)
    pane.append(
        link(
            "Update report",
            lambda: view.task(view.deployment.update_report, view.updated),
            "SquareTerminal",
            status.details.partition("\n")[0]
            if status.ready and status.details
            else "Inspect the last check and any errors.",
        )
    )
    prefs = view.s.active or {}
    automatic = prefs.get("system.autoPrepare")
    if automatic is None:
        schedule = "Automatic preparation and recovery"
    else:
        schedule = (
            "Weekly preparation on AC power"
            if automatic
            else "Automatic preparation off"
        )
    links = box(
        link("Maintenance", lambda: view.go("system"), "SlidersHorizontal", schedule),
        link(
            "Backups",
            lambda: view.navigate("backups"),
            "DatabaseBackup",
            "Protect personal files before updating.",
        ),
    )
    links.set_homogeneous(True)
    pane.append(links)
