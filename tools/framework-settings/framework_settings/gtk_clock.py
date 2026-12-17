"""One minute timer for all outputs, independent of the window list."""

import time
from datetime import datetime

from .clock import face, until_minute
from .gtk_window import Gio, GLib, Gtk, Window, box, button, label


class Clock:
    timer = 0

    def __init__(self, app):
        self.action = Gio.SimpleAction.new_stateful(
            "clock", None, GLib.Variant("s", "")
        )
        self.action.set_enabled(False)
        app.add_action(self.action)
        self.refresh()
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        except GLib.Error:
            return
        bus.signal_subscribe(
            "org.freedesktop.login1",
            "org.freedesktop.login1.Manager",
            "PrepareForSleep",
            "/org/freedesktop/login1",
            None,
            0,
            self.resume,
        )
        bus.signal_subscribe(
            "org.freedesktop.timedate1",
            "org.freedesktop.DBus.Properties",
            "PropertiesChanged",
            "/org/freedesktop/timedate1",
            None,
            0,
            self.refresh,
        )

    def resume(self, bus, sender, path, iface, name, params):
        if not params.unpack()[0]:
            self.refresh()

    def minute(self):
        self.timer = 0
        self.refresh()
        return False

    def refresh(self, *_):
        if self.timer:
            GLib.source_remove(self.timer)
        time.tzset()
        now = datetime.now()
        self.action.set_state(GLib.Variant("s", face(now)))
        self.timer = GLib.timeout_add(until_minute(now), self.minute)
        return False


class Calendar(Window):
    def __init__(self):
        super().__init__("calendar", "Calendar", 358, 360)
        grid = Gtk.Calendar()
        grid.set_show_day_names(True)
        selected = label("", "muted", True)

        def today():
            grid.select_day(GLib.DateTime.new_now_local())

        def date(*_):
            selected.set_text(grid.get_date().format("%d/%m/%Y"))

        grid.connect("day-selected", date)
        date()
        self.root.append(
            box(
                label(GLib.DateTime.new_now_local().format("%A, %B %e"), "strong"),
                grid,
                box(selected, button("Today", today)),
                vertical=True,
                style="panel",
            )
        )
