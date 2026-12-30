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
            child.append(label(text, expand=True, wrap=style == "nav"))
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


def link(title, action, image, detail=""):
    """A destination rather than a setting or a command."""
    b = button(title, action, "choice")
    text = box(label(title, "strong", True, True), vertical=True, gap=3)
    if detail:
        text.append(label(detail, "muted", True, True))
        b.update_property([Gtk.AccessibleProperty.DESCRIPTION], [detail])
    b.set_child(box(icon(image), text, icon("ChevronRight"), gap=12))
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
    back: Any = None
    modal: Any = None
    page: str = ""
    query: str = ""
    feedback: str = ""
    embedded = False
    readonly = False
    compact = False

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
        self.status.connect(
            "notify::label", lambda item, _: item.set_tooltip_text(item.get_text())
        )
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
            self.compact = self.win.get_default_size()[0] < 850
            self.search.set_max_width_chars(8 if self.compact else 16)
            self.search.set_width_chars(7 if self.compact else 11)
            self.search.set_property(
                "placeholder-text", "Search" if self.compact else "Search settings"
            )
            self.navigation(not self.compact)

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
        self.adapt()
        self.win.present()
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
            if self.busy:
                self.feedback = message
            self.status.set_text(message)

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
        self.feedback = ""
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
            if self.feedback and not self.closed:
                self.status.set_text(self.feedback)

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
            description = label(body, "copy", True, True)
            description.set_selectable(True)
            content.append(description)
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
        cancel = button(
            "Cancel" if options or any((actions or {}).values()) else "Close", end
        )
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
            if self.compact and self.sidebar.get_visible():
                self.menu_toggle()
                return True
            if self.nav and self.search.get_text():
                self.search.set_text("")
                self.search.grab_focus()
                return True
            return self.close()
        if self.search is not None and (
            (key == Gdk.KEY_f and state & Gdk.ModifierType.CONTROL_MASK)
            or (key == Gdk.KEY_slash and not isinstance(self.win.get_focus(), Gtk.Text))
        ):
            if self.compact:
                self.navigation(False)
            self.search.grab_focus()
            self.search.select_region(0, -1)
            return True
        return self.motion(self.win, key)

    def shell(self, nav):
        self.sidebar = box(vertical=True, style="side", gap=3)
        self.sidebar.set_size_request(234, -1)
        self.back = button(
            "", self.menu_toggle, "flat", "ArrowLeft", "Back to settings"
        )
        self.sidebar.append(
            box(
                icon("Framework"),
                label(self.title, "brand", True),
                self.back,
                style="identity",
            )
        )
        self.search = Gtk.SearchEntry(placeholder_text="Search settings")
        self.search.set_tooltip_text("Search settings   Ctrl+F or /")
        self.search.set_search_delay(100)
        self.search.connect("search-changed", self.search_changed)
        self.search.connect("activate", self.focus_results)
        items = box(vertical=True, gap=2)
        for name, (title, svg) in nav.items():
            b = button(title, lambda n=name: self.go(n), "nav", image=svg, hint=title)
            items.append(b)
            self.nav[name] = b
        self.sidebar.append(scroll(items))
        self.heading = label("", "headline", True, True)
        self.search.set_size_request(184, -1)
        self.top = box(
            button("", self.menu_toggle, "flat", "PanelLeft", "Toggle navigation"),
            self.heading,
            self.search,
            button("", self.maximize, "flat", "Maximize2", "Toggle full screen"),
            button("", self.close, "flat", "X", "Close"),
        )
        self.body = box(vertical=True, gap=7)
        self.frame = scroll(self.body)
        self.footer = box(self.status, style="foot")
        self.content = box(
            self.top, self.frame, self.footer, vertical=True, gap=16, style="content"
        )
        self.root.append(box(self.sidebar, self.content, gap=0))

    def search_changed(self, *_):
        if self.search.get_text().strip() != self.query:
            self.frame.get_vadjustment().set_value(0)
            self.draw()

    def focus_results(self, *_):
        # Enter can arrive before GTK's delayed search-changed signal. Never
        # trigger a setting (or a maintenance action) just by searching for it.
        self.search_changed()
        self.body.child_focus(Gtk.DirectionType.TAB_FORWARD)

    def maximize(self):
        if self.win.is_fullscreen():
            self.win.unfullscreen()
        else:
            self.win.fullscreen()

    def menu_toggle(self):
        self.navigation(not self.sidebar.get_visible())
        if self.compact:
            (
                self.nav[self.page] if self.sidebar.get_visible() else self.search
            ).grab_focus()

    def navigation(self, opened):
        # A separate navigation view keeps the footer on screen at large font sizes.
        full = self.compact and opened
        self.content.set_visible(not full)
        self.sidebar.set_hexpand(full)
        self.sidebar.set_visible(opened)
        self.back.set_visible(full)
        (self.content.remove_css_class if opened else self.content.add_css_class)(
            "standalone"
        )
        (self.sidebar.add_css_class if full else self.sidebar.remove_css_class)(
            "standalone"
        )

    def go(self, page):
        self.page = page
        self.query = ""
        self.search.set_text("")
        if self.compact:
            self.navigation(False)
        self.frame.get_vadjustment().set_value(0)
        self.draw()

    def draw(self):
        clear(self.body)
        self.query = self.search.get_text().strip()
        for name, item in self.nav.items():
            (
                item.add_css_class
                if name == self.page and not self.query
                else item.remove_css_class
            )("current")
        self.heading.set_text(
            "Search results"
            if self.query
            else self.nav[self.page].get_tooltip_text() or self.page.title()
        )
        self.heading.set_tooltip_text(self.heading.get_text())

    def search_summary(self, count):
        if count:
            self.body.append(
                label(
                    f"{count} result{'s' if count != 1 else ''}   ·   Esc to clear",
                    "muted",
                )
            )
            return
        self.body.append(
            box(
                icon("Search"),
                box(
                    label("No matching settings", "strong", True),
                    label(
                        "Try fewer words, or press Esc to clear your search.",
                        "muted",
                        True,
                        True,
                    ),
                    vertical=True,
                    gap=4,
                ),
                button("Clear", lambda: self.search.set_text("")),
                style="card",
            )
        )
