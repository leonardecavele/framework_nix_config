"""Live controls and the compact popup use the same device actions as the TUI."""

import os
import shutil
import subprocess
import threading

from . import audio, session
from .controls import LINKS, PAGES, perform
from .gtk_window import (
    GLib,
    Gtk,
    Window,
    box,
    button,
    clear,
    icon,
    label,
    later,
    scroll,
)

NAV = {
    "network": ("Network", "Wifi"),
    "bluetooth": ("Bluetooth", "Bluetooth"),
    "sound": ("Sound", "Volume2"),
    "display": ("Displays", "Monitor"),
    "power": ("Power & battery", "Plug"),
    "usb": ("Devices", "Usb"),
    "media": ("Clipboard & capture", "Camera"),
    "accounts": ("Accounts", "KeyRound"),
    "backups": ("Backups", "DatabaseBackup"),
    "maintenance": ("Maintenance", "Gauge"),
}
ACTIONS = {
    "network": {"network": "Network profiles · nmtui (TUI)"},
    "bluetooth": {"bluetooth": "Pair devices · bluetuith (TUI)"},
    "display": {"display": "Arrange screens & preview a profile"},
    "usb": {
        "usb": "Mount or eject a USB drive",
        "input": "Input, microphone & camera",
        "firmware": "Firmware inventory",
    },
    "power": {k: PAGES["hardware"][k] for k in ("power", "profile", "sleep")},
}
TOOLS = {"passwd": "passwd", "bluetooth": "bluetuith", "network": "nmtui"}


class Settings(Window):
    watcher = None
    refresh_id = 0
    revision = 0
    writing = False
    generation = 0
    ready = False

    def __init__(self, page, readonly, area):
        self.snapshot = {}
        self.changes = {}
        self.quick = page == "quick"
        self.readonly = readonly
        w, h = area["width"], area["height"]
        if self.quick:
            super().__init__(
                "quick", "Quick settings", min(485, w - 24), min(465, h - 24)
            )
            self.area = area
            self.page = page
            self.win.connect("notify::is-active", self.focus)
            top = box(
                label(self.title, "headline", True),
                button(
                    "",
                    lambda: self.open_settings("sound"),
                    "flat",
                    "Settings",
                    "Open Framework Settings",
                ),
            )
            self.body = box(vertical=True)
            self.mixer = box(vertical=True)
            self.tiles = {}
            for pair in (("network", "bluetooth"), ("power", "display")):
                row = box()
                row.set_homogeneous(True)
                for key in pair:
                    name, image = NAV[key]
                    if key == "power":
                        name = "Power"
                    text = label("Checking…", "muted", True)
                    self.tiles[key] = text
                    b = button(name, lambda k=key: self.quick_action(k), "choice")
                    b.set_child(
                        box(
                            icon(image),
                            box(
                                label(name, "strong", True), text, vertical=True, gap=2
                            ),
                            icon("ChevronRight"),
                        )
                    )
                    row.append(b)
                self.body.append(row)
            self.body.append(self.mixer)
            self.bottom = box(vertical=True)
            self.body.append(self.bottom)
            self.root.append(
                box(
                    top,
                    scroll(self.body),
                    box(self.status, button("Power", self.power, "", "Power")),
                    vertical=True,
                    gap=16,
                    style="panel",
                )
            )
            self.load()
        else:
            super().__init__(
                "settings", "Framework Settings", min(1120, w - 32), min(745, h - 30)
            )
            self.shell(NAV)
            self.footer.append(button("Config   F1", self.open_config))
            self.go({"home": "sound", "hardware": "power"}.get(page, page))
        if readonly:
            self.notice("Read only")

    def place(self):
        # Sway workspace rectangles exclude Waybar, including on scaled outputs.
        if self.closed:
            return False
        width, height = self.win.get_default_size()
        x = max(0, self.area["width"] - (self.win.get_width() or width) - 14)
        y = max(0, self.area["height"] - (self.win.get_height() or height) - 12)
        self.background(
            lambda: session.run(
                "swaymsg",
                "-q",
                f'[app_id="^framework-quick$"] move position {x} px {y} px',
            ),
            lambda _: None,
        )
        return False

    def focus(self, *_):
        if self.win.is_active() and not self.ready:
            self.ready = True
            # Sway knows the surface only after the first configuration and focus.
            GLib.idle_add(self.place)
        elif not self.win.is_active() and self.ready and not self.busy:
            GLib.timeout_add(150, self.blur)

    def blur(self):
        if not self.busy and not self.win.is_active():
            self.finish()
        return False

    def open_settings(self, page):
        session.detached(
            "framework-settings",
            "--gui",
            "--page",
            page,
            *(["--read-only"] if self.readonly else []),
        )
        if self.quick:
            self.finish()

    def open_config(self):
        section = LINKS.get(self.page, "desktop")
        session.detached(
            "framework-config",
            "--gui",
            "--section",
            section,
            *(["--read-only"] if self.readonly else []),
        )
        if self.quick:
            self.finish()

    def key(self, _, key, code, state):
        from .gtk_window import Gdk

        if not self.busy and key == Gdk.KEY_F1:
            self.open_config()
            return True
        if not self.busy and key == Gdk.KEY_F5:
            self.reload()
            return True
        return super().key(_, key, code, state)

    def reload(self):
        if not self.closed:
            if self.quick:
                self.load()
            else:
                self.draw()

    def draw(self):
        self.stop_audio()
        super().draw()
        query = self.search.get_text().casefold().strip()
        if query:
            for page, (title, image) in NAV.items():
                actions = ACTIONS.get(page, PAGES.get(page, {}))
                if query in " ".join((title, *actions.values())).casefold():
                    self.body.append(
                        button(title, lambda k=page: self.go(k), "choice", image)
                    )
            return
        if self.page == "sound":
            self.mixer = box(vertical=True, gap=7)
            self.body.append(self.mixer)
            self.load_audio()
            self.body.append(
                button("Advanced mixer · wiremix (TUI)", lambda: self.act("audio"))
            )
            return
        self.bottom = box(vertical=True)
        self.body.append(self.bottom)
        if self.page in ("network", "bluetooth", "power", "display"):
            self.load()
        for key, title in ACTIONS.get(self.page, PAGES.get(self.page, {})).items():
            if key == "feishin" and not shutil.which("feishin"):
                continue
            if key in TOOLS and "(TUI)" not in title:
                title += "  ·  " + TOOLS[key] + " (TUI)"
            b = button(title, lambda k=key: self.act(k), "choice")
            b.get_child().set_xalign(0)
            b.get_child().set_wrap(True)
            self.body.append(b)

    def load(self):
        self.generation += 1
        gen = self.generation
        target = self.bottom

        def snapshot():
            data = session.snapshot()
            data["radio"] = session.query("nmcli", "radio", "wifi")
            return data

        self.background(
            snapshot,
            lambda d: (
                self.devices(d)
                if gen == self.generation and self.bottom is target
                else None
            ),
        )
        if self.quick:
            self.load_audio()

    def devices(self, data):
        self.snapshot = data
        clear(self.bottom)
        if self.quick:
            for key, widget in self.tiles.items():
                text = data.get(key, "Arrange")
                if key == "power":
                    text = data["profile"]
                widget.set_text(text)
                widget.set_tooltip_text(text)
        if self.page in ("network", "bluetooth"):
            status = data[self.page]
            self.bottom.append(label(status, "strong", True, True))
            if self.available(self.page):
                self.bottom.append(
                    button("Switch radio on or off", lambda: self.radio(self.page))
                )
        if self.page == "display":
            self.bottom.append(
                label(
                    "Each change has a 25 second automatic rollback.",
                    "muted",
                    True,
                    True,
                )
            )
        if self.quick or self.page == "power":
            if data["brightness"].endswith("%"):
                self.bottom.append(
                    self.slider(int(data["brightness"][:-1]), "Sun", None, "Brightness")
                )
            if not self.quick or data["power"] != "No battery":
                self.notice(data["power"])
            if not self.quick:
                self.bottom.append(label(data["profile"], "strong", True))

    def available(self, key):
        if key == "network":
            return (
                self.snapshot.get("radio") in ("enabled", "disabled")
                and self.snapshot["network"] != "No Wi-Fi"
            )
        return "Powered:" in self.snapshot.get("bluetooth", "")

    def quick_action(self, key):
        if self.readonly:
            return
        if key == "power":
            self.act("profile")
        elif key == "display":
            self.act("display")
        elif self.available(key):
            self.radio(key)
        else:
            self.open_settings(key)

    def radio(self, key):
        async def change():
            wifi = key == "network"
            enabled = (
                self.snapshot["radio"] == "enabled"
                if wifi
                else self.snapshot[key].endswith("yes")
            )
            new = "off" if enabled else "on"
            pick = await self.choose(
                NAV[key][0], {"radio": "Switch " + new, "page": "Profiles & devices"}
            )
            if pick == "radio":
                session.run(
                    *(
                        ["nmcli", "radio", "wifi", new]
                        if wifi
                        else ["bluetoothctl", "power", new]
                    )
                )
            elif pick == "page":
                later(self.open_settings, key)

        if not self.readonly:
            self.task(change, lambda _: self.reload())

    def power(self):
        async def choose():
            actions = {
                "lock": "Lock screen",
                "sleep": "Sleep options",
                "reboot": "Restart",
                "poweroff": "Power off",
                "logout": "Log out",
            }
            key = await self.choose("Power", actions)
            if key == "sleep":
                await perform(self, key)
            elif key == "lock":
                session.run("systemctl", "--user", "start", "swaylock.service")
            elif key and await self.review(
                actions[key] + "?",
                "Save your work. The current session will end.",
                actions[key],
            ):
                if key == "logout":
                    session.run("systemctl", "--user", "stop", "sway-session.target")
                    session.run("swaymsg", "-q", "exit")
                else:
                    session.run("systemctl", key)

        if not self.readonly:
            self.task(choose)

    def act(self, key):
        if key == "config":
            self.open_config()
        elif not self.quick and key in NAV and key != self.page:
            self.go(key)
        elif not self.readonly:
            self.task(lambda: perform(self, key), lambda _: self.reload())

    def native(self, *args):
        if not shutil.which(args[0]):
            raise ValueError(f"{args[0]} unavailable")
        session.detached("kitty", "--class", "framework-tool", *args)

    def stop_audio(self):
        self.revision += 1
        if self.watcher:
            self.watcher.terminate()
            self.watcher = None
        if self.refresh_id:
            GLib.source_remove(self.refresh_id)
            self.refresh_id = 0

    def finish(self):
        self.stop_audio()
        super().finish()

    def load_audio(self):
        if self.watcher is None:
            self.watcher = subprocess.Popen(
                ["pactl", "subscribe"],
                env={**os.environ, "LC_ALL": "C"},
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
            )
            threading.Thread(
                target=self.listen, args=(self.watcher,), daemon=True
            ).start()
        self.mixer.append(label("Checking PipeWire…", "muted"))
        self.refresh()

    def listen(self, proc):
        with proc:
            for event in proc.stdout:
                if any(k in event for k in ("on sink", "on source #", "on server")):
                    later(self.queue_refresh, proc)

    def queue_refresh(self, proc):
        if self.watcher is proc:
            if self.refresh_id:
                GLib.source_remove(self.refresh_id)
            self.refresh_id = GLib.timeout_add(230, self.refresh)

    def refresh(self):
        self.refresh_id = 0
        self.revision += 1
        rev = self.revision

        unavailable = []

        def read():
            return audio.devices(self.quick, unavailable)

        def update(rows):
            if rev != self.revision or self.writing or self.changes:
                return
            clear(self.mixer)
            if unavailable:
                self.mixer.append(
                    button(
                        "Unavailable · " + ", ".join(unavailable) + " · Retry",
                        self.refresh,
                    )
                )
            elif not rows:
                self.mixer.append(button("No audio device · Retry", self.refresh))
                return
            last = ""
            for kind, index, name, level, muted, active in rows:
                if last != kind and not self.quick:
                    self.mixer.append(
                        label(
                            {
                                "sink": "Output",
                                "source": "Microphone",
                                "sink-input": "Applications",
                            }[kind],
                            "section",
                        )
                    )
                last = kind
                target = (kind, index)
                if not self.quick:
                    b = button(
                        name,
                        lambda t=target: self.set_audio(t, "default"),
                        "chosen" if active and kind != "sink-input" else "choice",
                    )
                    b.set_child(
                        box(
                            icon(
                                "Mic"
                                if kind == "source"
                                else "Headphones"
                                if kind == "sink"
                                else "Music2"
                            ),
                            label(name, "strong", True),
                        )
                    )
                    if kind != "sink-input":
                        if active:
                            b.get_child().append(label("Default", "muted"))
                        self.mixer.append(b)
                    else:
                        self.mixer.append(label(name, "strong", True))
                if active or kind == "sink-input":
                    self.mixer.append(
                        self.slider(
                            level,
                            "VolumeX"
                            if muted
                            else "Mic"
                            if kind == "source"
                            else "Volume2",
                            target,
                            name,
                        )
                    )

        self.background(read, update)
        return False

    def set_audio(self, target, action, level=0):
        if self.readonly:
            return
        self.writing = True

        def run():
            try:
                if target:
                    audio.set_device(target[0], target[1], action, level)
                else:
                    session.run(
                        "brightnessctl",
                        "-c",
                        "backlight",
                        "-n",
                        "1",
                        "set",
                        f"{level}%",
                    )
            finally:
                later(self.written)

        self.background(run, lambda _: None)

    def written(self):
        self.writing = False
        if self.watcher:
            self.queue_refresh(self.watcher)

    def slider(self, value, image, target, title):
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        scale.update_property([Gtk.AccessibleProperty.LABEL], [title])
        scale.set_value(value)
        scale.set_hexpand(True)
        level = label(str(value) + "%")
        level.set_width_chars(5)

        def apply():
            self.changes.pop(target, None)
            self.set_audio(target, "volume", round(scale.get_value()))
            return False

        def adjust(*_):
            level.set_text(f"{round(scale.get_value())}%")
            if target in self.changes:
                GLib.source_remove(self.changes[target])
            self.changes[target] = GLib.timeout_add(115, apply)

        scale.connect("value-changed", adjust)
        item = box(
            button(
                "", lambda: self.set_audio(target, "mute"), "flat", image, "Toggle mute"
            )
            if target
            else icon(image),
            scale,
            level,
            gap=12,
            style="card",
        )
        item.set_sensitive(not self.readonly)
        return item
