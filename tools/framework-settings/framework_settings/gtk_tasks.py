"""Bridge GTK4, the installed desktop catalogue, Sway and Waybar's GTK3 group."""

import asyncio
from pathlib import Path

from . import session, workspace
from .applications import Catalog, DiscordCounter, Scope, Tasks, process
from .gtk_clock import Clock
from .gtk_previews import Hover, Preview
from .gtk_window import (
    Gdk,
    Gio,
    GLib,
    Gtk,
    Window,
    box,
    button,
    icon,
    label,
    logo,
    scroll,
)
from .local import DesktopState

FORMAT = "a(sssss)"


def secondary(widget, action):
    click = Gtk.GestureClick(button=3)
    click.connect("pressed", lambda *_: action())
    widget.add_controller(click)
    keys = Gtk.EventControllerKey()
    keys.connect(
        "key-pressed",
        lambda _, key, code, state: (
            (action() or True)
            if key == Gdk.KEY_Menu
            or (key == Gdk.KEY_F10 and state & Gdk.ModifierType.SHIFT_MASK)
            else False
        ),
    )
    widget.add_controller(keys)


class Taskbar:
    pending = 0

    def __init__(self, desktop, app):
        self.desktop = desktop
        self.counter = DiscordCounter()
        self.edge = workspace.DesktopEdge()
        self.clock = Clock(app)
        self.hover = Hover(self)
        self.launches = {}
        self.catalog = Catalog(Gio.AppInfo.get_all())
        state = DesktopState("taskbar")
        if state.error:
            desktop.error(state.error)
        self.tasks = Tasks(self.catalog, state)
        self.monitor = Gio.AppInfoMonitor.get()
        self.monitor.connect("changed", self.refresh)
        self.action = Gio.SimpleAction.new_stateful(
            "tasks", None, GLib.Variant(FORMAT, [])
        )
        self.action.set_enabled(False)
        bar = Gio.SimpleAction.new("bar", GLib.VariantType.new("(sssi)"))
        bar.connect("activate", self.clicked)
        app.add_action(bar)
        app.add_action(self.action)
        bus = app.get_dbus_connection()
        if bus:
            bus.signal_subscribe(
                None,
                "com.canonical.Unity.LauncherEntry",
                "Update",
                None,
                None,
                0,
                self.unread,
            )
            bus.signal_subscribe(
                "org.freedesktop.DBus",
                "org.freedesktop.DBus",
                "NameOwnerChanged",
                "/org/freedesktop/DBus",
                None,
                0,
                self.lost,
            )
        self.update()

    def refresh(self, *_):
        self.catalog = Catalog(Gio.AppInfo.get_all())
        self.tasks.catalog = self.catalog
        self.update()

    def changed(self, event):
        if event.get("change") == "unspecified" or (
            "current" in event and event.get("change") == "focus"
        ):
            self.hover.clear()
        if (
            event.get("change") == "title"
            and not self.hover.view
            and self.desktop.mode != "choose"
        ):
            return
        if not self.pending:
            self.pending = GLib.timeout_add(16, self.update)

    def update(self):
        self.pending = 0
        try:
            self.tasks.update(workspace.snapshot())
        except RuntimeError:
            return False
        for key in list(self.launches):
            if self.tasks.groups.get(key):
                GLib.source_remove(self.launches.pop(key))
        if self.counter.pid and self.counter.pid not in self.discord_pids():
            self.counter.lost(self.counter.owner)
        self.publish()
        view = self.desktop.visible
        for preview in (self.hover.view, view):
            if isinstance(preview, Preview):
                preview.update(self.tasks.groups.get(preview.key_id, []))
        live = {item.target for item in self.tasks.windows}
        if isinstance(view, Context) and any(
            w.target not in live for w in view.windows
        ):
            if not view.busy:
                view.finish()
            elif view.modal:
                view.modal.close()
        return False

    def discord_pids(self):
        return {
            win.pid
            for win in self.tasks.groups.get("discord.desktop", [])
            if win.native
        }

    def unread(self, bus, sender, path, iface, signal, payload):
        if payload.get_type_string() != "(sa{sv})" or not self.discord_pids():
            return
        uri, props = payload.unpack()
        if (
            uri != "application://discord.desktop"
            or not sender
            or not sender.startswith(":")
        ):
            return
        try:
            pid = bus.call_sync(
                "org.freedesktop.DBus",
                "/org/freedesktop/DBus",
                "org.freedesktop.DBus",
                "GetConnectionUnixProcessID",
                GLib.Variant("(s)", (sender,)),
                None,
                0,
                350,
                None,
            ).unpack()[0]
            if (
                pid not in self.discord_pids()
                or Path(process(pid)[1])
                .name.lower()
                .strip(".")
                .removesuffix("-wrapped")
                != "discord"
            ):
                return
        except (GLib.Error, OSError, ValueError):
            return
        self.counter.update(sender, pid, props)
        self.publish()

    def lost(self, bus, sender, path, iface, signal, payload):
        name, _old, new = payload.unpack()
        if not new and self.counter.lost(name):
            self.publish()

    def publish(self):
        field = ("!window", "", "", "float", "No active application")
        for win in self.tasks.windows:
            if (
                win.active
                and win.identity != workspace.PANEL
                and not (self.desktop.visible and self.desktop.visible.busy)
            ):
                mode = "tile" if win.floating else "float"
                keys = self.desktop.prefs.get("keybindings.sway.tile", [])
                hint = mode.title() + " window  " + " / ".join(keys)
                field = ("!window", str(win.id), win.output, mode, hint)
        rows: list[tuple[str, str, str, str, str]] = [field]
        for key, title, image, status, badge in self.tasks.rows(self.counter.badge):
            if status == "closed" and key in self.launches:
                status = "launching"
            rows.append((key, title, image, status, badge))
        state = GLib.Variant(FORMAT, rows)
        if not state.equal(self.action.get_state()):
            self.action.set_state(state)

    def change(self, key, action, identity=None):
        self.tasks.change(key, action, identity)
        self.publish()

    def clicked(self, _, payload):
        action, key, output, x = payload.unpack()
        if action == "hover":
            self.hover.point(key, output, x)
            return
        if action == "leave":
            self.hover.leave(key, output)
            return
        self.hover.clear()
        view = self.desktop.visible
        if view and (view.busy or view.modal):
            view.notice("Finish this operation first.")
            (view.modal or view.win).present()
            return
        try:
            if action in ("menu", "search", "settings", "calendar"):
                self.desktop.dispatch([action], output, 0)
            elif action == "edge":
                self.desktop.hide()
                self.edge.toggle(output)
            elif action == "mode":
                target = next((w for w in self.tasks.windows if str(w.id) == key), None)
                if target:
                    workspace.toggle_mode(target, output)
            elif action == "more":
                self.desktop.dispatch(["more"], output, x)
            elif key in self.tasks.groups:
                if action in ("context", "choose"):
                    self.desktop.dispatch([action, key], output, x)
                elif action == "open":
                    self.open(key, output, x)
        except (ValueError, RuntimeError, OSError, GLib.Error) as exc:
            session.detached("notify-send", "Framework", str(exc))

    def launch_timeout(self, key):
        self.launches.pop(key, None)
        self.publish()
        return False

    def open(self, key, output="", x=0):
        windows = self.tasks.groups.get(key, [])
        if len(windows) > 1:
            self.desktop.dispatch(["choose", key], output, x)
            return
        if windows:
            workspace.focus(self.tasks.recent(key))
        else:
            if key in self.launches:
                return
            info = self.catalog.apps.get(key)
            if not info:
                raise ValueError("This application is no longer installed.")
            if output:
                workspace.workarea(output)
            if key == "nvim.desktop":
                session.detached("kitty", "--class", "framework-neovim", "nvim")
            elif key in ("framework-settings.desktop", "framework-config.desktop"):
                self.desktop.dispatch(
                    ["settings" if key == "framework-settings.desktop" else "config"],
                    output,
                )
                return
            elif not info.launch(
                [], Gdk.Display.get_default().get_app_launch_context()
            ):
                raise ValueError("Could not start " + self.catalog.title(key))
            self.launches[key] = GLib.timeout_add(5000, self.launch_timeout, key)
            self.publish()
        self.desktop.hide()


class Context(Window):
    def __init__(self, bar, key, h):
        self.bar, self.target = bar, key
        self.windows = list(bar.tasks.groups.get(key, []))
        count = (4 if self.windows else 2) if key else len(bar.tasks.groups)
        super().__init__("context", "Applications", 306, min(h - 22, 44 * count + 16))
        items = box(vertical=True, gap=0, style="fly")
        self.root.append(items if key else scroll(items))
        self.rows = []
        self.choices = {}

        def row(title, image, fn):
            b = button(title, fn, "nav", hint=title)
            b.set_child(box(image, label(title, expand=True)))
            items.append(b)
            self.rows.append(b)
            return b

        for app in [key] if key else bar.tasks.groups:
            b = row(
                bar.catalog.title(app),
                logo(bar.catalog, app, 21),
                lambda k=app: self.open(k),
            )
            if not key:
                self.choices[b] = app
                if app == "discord.desktop" and bar.counter.badge:
                    b.get_child().append(label(bar.counter.badge, "strong"))
                secondary(
                    b,
                    lambda k=app: self.owner.dispatch(
                        ["context", k], self.owner.output
                    ),
                )
        if not key:
            return
        pinned = key in bar.tasks.pins
        row(
            "Unpin from taskbar" if pinned else "Pin to taskbar",
            icon("PinOff" if pinned else "Pin"),
            lambda: self.task(self.pin, self.complete),
        )
        if self.windows:
            end = row(
                "End task",
                icon("Ban"),
                lambda: self.task(self.terminate, self.complete),
            )
            try:
                self.scope = Scope.inspect(self.windows, bar.tasks.windows)
            except (OSError, ValueError) as exc:
                end.set_sensitive(False)
                end.set_tooltip_text(str(exc))
            row(
                "Close window",
                icon("X"),
                lambda: self.task(self.request_close, self.complete),
            )

    def key(self, _, key, code, state):
        from .gtk_menu import move

        if not self.busy and not self.target:
            app = self.choices.get(self.win.get_focus())
            if key == Gdk.KEY_Up and self.bar.tasks.groups.get(app):
                self.owner.dispatch(["choose", app], self.owner.output)
                return True
            if key in (Gdk.KEY_Left, Gdk.KEY_Right):
                return move(
                    self.rows, Gdk.KEY_Up if key == Gdk.KEY_Left else Gdk.KEY_Down
                )
        return (not self.busy and move(self.rows, key)) or super().key(
            _, key, code, state
        )

    def complete(self, result):
        if result or (self.windows and self.target not in self.bar.tasks.groups):
            self.finish()

    def open(self, key):
        try:
            self.bar.open(key)
        except (OSError, ValueError, RuntimeError, GLib.Error) as error:
            message = str(error)
            self.task(lambda: self.review("Application unavailable", message))

    async def pin(self):
        key = self.target
        matching = None
        if key.startswith("?"):
            matching = key[1:]
            key = await self.choose(
                "Associate with an installed application",
                {k: self.bar.catalog.title(k) for k in sorted(self.bar.catalog.apps)},
            )
            if not key:
                return False
        # All changes to the task list run on the GTK thread.
        await self.dialog(lambda done: self.save_pin(done, key, matching))
        return True

    def save_pin(self, done, key, identity):
        if identity:
            workspace.resolve(self.windows[0], workspace.snapshot())
        self.bar.change(
            key,
            "unpin" if key in self.bar.tasks.pins and not identity else "pin",
            identity,
        )
        done(True)

    async def request_close(self):
        target = self.windows[0]
        if len(self.windows) > 1:
            selected = await self.choose(
                "Close one window",
                {
                    str(w.id): f"{w.workspace} · {w.output}    {w.title}"
                    for w in self.windows
                },
            )
            if not selected:
                return False
            target = next(w for w in self.windows if str(w.id) == selected)
        workspace.command(workspace.resolve(target, workspace.snapshot()), "kill")
        return True

    async def terminate(self):
        text = f"{self.bar.catalog.title(self.target)} · {len(self.windows)} window(s)\nUnsaved work may be lost."
        if await self.review("End task?", text, "End task") != "yes":
            return False
        if not await asyncio.to_thread(self.scope.send, self.windows):
            if await self.review("Still running", text, "Force end") != "yes":
                return False
            await asyncio.to_thread(self.scope.send, self.windows, True)
        return True


def preferences(view):
    bar = view.owner.bar

    def change(key, action):
        try:
            bar.change(key, action)
            view.draw()
        except (ValueError, OSError) as exc:
            view.notice(str(exc))

    view.body.append(
        label(
            "Saved immediately for this account. Use All apps to add pins.",
            "muted",
            True,
            True,
        )
    )
    for key in bar.tasks.pins:
        controls = box(
            *(
                button("", lambda k=key, a=action: change(k, a), "flat", img, hint)
                for action, img, hint in [
                    ("left", "ArrowLeft", "Move left"),
                    ("right", "ArrowRight", "Move right"),
                    ("unpin", "PinOff", "Unpin from taskbar"),
                ]
            )
        )
        controls.set_sensitive(not view.s.readonly)
        view.body.append(
            box(
                logo(bar.catalog, key),
                label(bar.catalog.title(key), expand=True),
                controls,
                style="card",
            )
        )
    view.body.append(button("All apps", lambda: view.navigate("search")))
    for key in ("appearance.bar", "appearance.barHeight", "appearance.motion"):
        view.body.append(
            button(
                view.schema.fields[key]["title"] + "   ·   " + str(view.s.values[key]),
                lambda k=key: view.change(k),
            )
        )
