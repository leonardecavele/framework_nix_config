"""GTK is imported only for desktop entry points. Keep all widgets on the main thread."""

import asyncio
import concurrent.futures
import subprocess
import time
from importlib import import_module
from pathlib import Path
from typing import Any

gi = import_module("gi")
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
Gtk, Gdk, GLib, Pango, Gio = (
    import_module("gi.repository." + mod)
    for mod in ("Gtk", "Gdk", "GLib", "Pango", "Gio")
)

ICONS = Path("/etc/framework/icons")


def box(*items, vertical=False, gap=10, style=""):
    widget = Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL
        if vertical
        else Gtk.Orientation.HORIZONTAL,
        spacing=gap,
    )
    if style:
        widget.add_css_class(style)
    for child in items:
        widget.append(child)
    return widget


def label(text, style="", expand=False, wrap=False):
    item = Gtk.Label(label=text, xalign=0, hexpand=expand, wrap=wrap)
    if wrap:
        item.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    elif expand:
        item.set_ellipsize(Pango.EllipsizeMode.END)
        item.set_width_chars(2)
        item.set_tooltip_text(text)
    if style:
        item.add_css_class(style)
    return item


def icon(name):
    image = Gtk.Image.new_from_file(str(ICONS / (name + ".svg")))
    image.set_pixel_size(21)
    return image


def logo(catalog, key, size=27):
    image = Gtk.Image.new_from_gicon(Gio.Icon.new_for_string(catalog.image(key)))
    image.set_pixel_size(size)
    return image


def button(text, action, style="", image="", hint=""):
    b = Gtk.Button()
    if image:
        child = box(icon(image))
        if text:
            child.append(label(text, expand=True))
        b.set_child(child)
    else:
        b.set_label(text)
    if hint:
        b.set_tooltip_text(hint)
    b.update_property([Gtk.AccessibleProperty.LABEL], [text or hint])
    if style:
        b.add_css_class(style)
    b.connect("clicked", lambda _: action())
    return b


def scroll(child):
    frame = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
    frame.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    frame.set_child(child)
    return frame


def clear(parent):
    while child := parent.get_first_child():
        parent.remove(child)


def later(fn, *args):
    def call():
        fn(*args)
        return False

    GLib.idle_add(call)


class Window:
    """One foreground operation at a time. Never start a nested GTK event loop."""

    busy = False
    closed = False
    last_g = 0.0
    owner: Any = None
    popup: Any = None
    active_once = False
    hiding = False
    animation: Any = None
    heading: Any = None
    top: Any = None
    body: Any = None
    frame: Any = None
    footer: Any = None
    content: Any = None
    search: Any = None
    sidebar: Any = None
    modal: Any = None
    page: str = ""
    embedded = False
    readonly = False

    def __init__(self, role: str, title: str, width: int, height: int):
        self.nav = {}
        self.role = role
        self.title = title
        self.win = Gtk.Window(
            title=title, decorated=False, default_width=width, default_height=height
        )
        self.win.connect("close-request", self.close)
        self.win.add_css_class("framework")
        self.win.add_css_class(role)
        self.win.connect("notify::is-active", self.focus_changed)
        self.status = label("", "muted", True)
        self.root = box(vertical=True, gap=0)
        self.win.set_child(self.root)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.key)
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self.win.add_controller(keys)
        self.executor = concurrent.futures.ThreadPoolExecutor(
            3, thread_name_prefix="desktop"
        )
        self.win.connect("notify::default-width", self.adapt)

    def adapt(self, *_):
        if self.sidebar is not None:
            self.sidebar.set_visible(self.win.get_default_size()[0] >= 850)

    def focus_changed(self, *_):
        if self.win.is_active():
            self.active_once = True
        elif self.active_once and self.owner is not None:
            GLib.timeout_add(125, self.owner.blur, self)

    def dismiss_child(self):
        if self.popup:
            self.popup.popdown()

    def navigate(self, page, config=False):
        self.owner.visit(page, config, self.readonly)

    def show(self):
        self.win.present()
        self.adapt()
        if self.search is not None:
            self.search.grab_focus()

    def reveal(self):
        self.hiding = False
        if self.animation:
            self.animation.play(True)

    def dismiss(self):
        if self.hiding:
            return
        if self.animation and self.animation.slide.value > 0:
            self.dismiss_child()
            self.hiding = True
            self.animation.play(False)
        else:
            self.finish()

    def close(self, *_):
        if not self.busy:
            self.dismiss()
        return True

    def finish(self):
        if self.closed:
            return
        self.closed = True
        if self.animation:
            self.animation.stop()
        self.dismiss_child()
        self.win.destroy()
        self.executor.shutdown(wait=False, cancel_futures=True)
        if self.owner:
            self.owner.finished(self)

    def notice(self, message):
        def set_text():
            self.status.set_text(message)
            self.status.set_tooltip_text(message)

        later(set_text)

    def background(self, fn, done, *, operation=False):
        def receive(job):
            if self.closed:
                return
            if error := job.exception():
                self.notice(str(error))
                if operation:
                    self.busy = False
                    self.root.set_sensitive(True)
                return
            done(job.result())

        self.executor.submit(fn).add_done_callback(lambda job: later(receive, job))

    def task(self, fn, done=None):
        if self.busy:
            return
        self.busy = True
        self.root.set_sensitive(False)
        self.status.set_text("Working…")

        async def run():
            try:
                return await fn()
            except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as e:
                await self.review("Action unavailable", str(e))

        def complete(value):
            self.busy = False
            self.root.set_sensitive(True)
            if self.status.get_text() == "Working…":
                self.status.set_text("")
            if done:
                done(value)

        self.background(lambda: asyncio.run(run()), complete, operation=True)

    async def dialog(self, build):
        result = concurrent.futures.Future()

        def display():
            try:
                build(result.set_result)
            except (
                RuntimeError,
                OSError,
                ValueError,
                TypeError,
                AttributeError,
                GLib.Error,
            ) as exc:
                result.set_exception(exc)

        later(display)
        return await asyncio.wrap_future(result)

    def form(
        self,
        send,
        title,
        body="",
        actions=None,
        fields=None,
        options=None,
        preview=None,
    ):
        w = Gtk.Window(transient_for=self.win, modal=True, decorated=False, title=title)
        self.modal = w
        w.set_default_size(
            min(630, max(320, self.win.get_width() - 40)),
            min(
                470 if options or fields or preview or len(body) > 250 else 315,
                max(230, self.win.get_height() - 40),
            ),
        )
        content = box(vertical=True, gap=12)
        buttons = box(gap=8)
        tail = label("", expand=True)
        header = label(title, "headline", True, True)
        header.set_lines(3)
        w.set_child(
            box(header, scroll(content), buttons, style="dialog", vertical=True, gap=16)
        )
        entries = {}

        def end(value=None):
            if self.modal is w:
                self.modal = None
                w.destroy()
                send(value)
            return True

        def submit(key):
            if key == "yes" and entries:
                end({name: entry.get_text() for name, entry in entries.items()})
            else:
                end(key)

        if body:
            content.append(label(body, "copy", True, True))
        if preview:
            pic = Gtk.Picture.new_for_filename(str(preview))
            pic.set_size_request(-1, 180)
            pic.set_content_fit(Gtk.ContentFit.CONTAIN)
            content.append(pic)
        for key, (caption, value) in (fields or {}).items():
            content.append(label(caption, "muted", True, True))
            entry = Gtk.PasswordEntry() if key == "password" else Gtk.Entry()
            entry.set_text(value)
            entry.update_property([Gtk.AccessibleProperty.LABEL], [caption])
            entries[key] = entry
            content.append(entry)
        for key, caption in (options or {}).items():
            option = button(caption, lambda k=key: end(k), "choice")
            option.get_child().set_ellipsize(Pango.EllipsizeMode.END)
            option.set_tooltip_text(caption)
            option.get_child().set_xalign(0)
            content.append(option)
        cancel = button("Cancel" if options or actions else "Close", end)
        buttons.append(cancel)
        buttons.append(tail)
        for key, caption in (actions or {}).items():
            if caption:
                buttons.append(
                    button(
                        caption,
                        lambda k=key: submit(k),
                        "primary" if key == "yes" else "",
                    )
                )
        w.connect("close-request", lambda *_: end())
        keys = Gtk.EventControllerKey()
        keys.connect(
            "key-pressed",
            lambda _, key, *args: (
                end() if key == Gdk.KEY_Escape else self.motion(w, key)
            ),
        )
        w.add_controller(keys)
        w.present()
        if entries:
            next(iter(entries.values())).grab_focus()
        elif not options:
            cancel.grab_focus()

    async def review(self, title, body, confirm="", prompt=None, secondary=""):
        fields = {"value": ("Value", prompt)} if prompt is not None else None
        result = await self.dialog(
            lambda done: self.form(
                done, title, body, {"secondary": secondary, "yes": confirm}, fields
            )
        )
        return result["value"] if isinstance(result, dict) else result

    async def credentials(self, title, fields):
        return await self.dialog(
            lambda done: self.form(
                done, title, fields=fields, actions={"yes": "Continue"}
            )
        )

    async def choose(self, title, items):
        if not items:
            await self.review(title, "Nothing available in this session.")
            return None
        return await self.dialog(lambda done: self.form(done, title, options=items))

    async def pick(self, title, folder=False):
        def open_file(send):
            chooser = Gtk.FileDialog(title=title)

            def chosen(c, res):
                try:
                    path = (c.select_folder_finish if folder else c.open_finish)(
                        res
                    ).get_path()
                    send(Path(path) if path else None)
                except GLib.Error:
                    send(None)

            (chooser.select_folder if folder else chooser.open)(self.win, None, chosen)

        return await self.dialog(open_file)

    async def folder(self, title):
        return await self.pick(title, True)

    def motion(self, w, key):
        focus = w.get_focus()
        if isinstance(focus, (Gtk.Text, Gtk.Entry, Gtk.PasswordEntry)):
            return False
        if key in (Gdk.KEY_j, Gdk.KEY_k):
            return w.child_focus(
                Gtk.DirectionType.TAB_FORWARD
                if key == Gdk.KEY_j
                else Gtk.DirectionType.TAB_BACKWARD
            )
        if key == Gdk.KEY_l and isinstance(focus, Gtk.Button):
            return focus.activate()
        if key == Gdk.KEY_h:
            return w.child_focus(Gtk.DirectionType.LEFT)
        if key in (Gdk.KEY_g, Gdk.KEY_G):
            if key == Gdk.KEY_g and time.monotonic() - self.last_g > 0.6:
                self.last_g = time.monotonic()
                return True
            w.set_focus(None)
            w.child_focus(
                Gtk.DirectionType.TAB_FORWARD
                if key == Gdk.KEY_g
                else Gtk.DirectionType.TAB_BACKWARD
            )
            return True
        return False

    def key(self, _, key, code, state):
        if self.busy:
            return False
        if self.popup is not None:
            return False
        if key == Gdk.KEY_Escape:
            return self.close()
        if self.search is not None and (
            (key == Gdk.KEY_f and state & Gdk.ModifierType.CONTROL_MASK)
            or (key == Gdk.KEY_slash and not isinstance(self.win.get_focus(), Gtk.Text))
        ):
            self.search.grab_focus()
            return True
        return self.motion(self.win, key)

    def shell(self, nav):
        self.sidebar = box(vertical=True, style="side", gap=3)
        self.sidebar.set_size_request(234, -1)
        self.sidebar.append(box(icon("Framework"), label(self.title, "brand")))
        self.search = Gtk.SearchEntry(placeholder_text="Search settings")
        self.search.connect("search-changed", lambda _: self.draw())
        items = box(vertical=True, gap=4)
        for name, (title, svg) in nav.items():
            b = button(title, lambda n=name: self.go(n), "nav", image=svg, hint=title)
            items.append(b)
            self.nav[name] = b
        self.sidebar.append(scroll(items))
        self.heading = label("", "headline", True)
        self.search.set_size_request(170, -1)
        self.search.set_max_width_chars(18)
        self.search.set_width_chars(12)
        self.top = box(
            button("", self.menu_toggle, "flat", "PanelLeft", "Toggle navigation"),
            self.heading,
            self.search,
            button("", self.maximize, "flat", "Maximize2", "Toggle full screen"),
            button("", self.close, "flat", "X", "Close"),
        )
        self.body = box(vertical=True, gap=7)
        self.frame = scroll(self.body)
        self.footer = box(self.status)
        self.content = box(
            self.top, self.frame, self.footer, vertical=True, gap=16, style="content"
        )
        self.root.append(box(self.sidebar, self.content, gap=0))

    def maximize(self):
        if self.win.is_fullscreen():
            self.win.unfullscreen()
        else:
            self.win.fullscreen()

    def menu_toggle(self):
        self.sidebar.set_visible(not self.sidebar.get_visible())

    def go(self, page):
        self.page = page
        self.search.set_text("")
        if self.win.get_width() < 850:
            self.sidebar.set_visible(False)
        self.frame.get_vadjustment().set_value(0)
        self.draw()

    def draw(self):
        clear(self.body)
        for name, item in self.nav.items():
            (item.add_css_class if name == self.page else item.remove_css_class)(
                "current"
            )
        self.heading.set_text(
            self.nav[self.page].get_tooltip_text() or self.page.title()
        )
