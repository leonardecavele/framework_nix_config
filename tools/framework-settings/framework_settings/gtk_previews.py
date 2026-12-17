"""Non-focusing hover cards and an explicit, keyboard-accessible window chooser."""

from importlib import import_module

from . import workspace
from .gtk_window import Gdk, GLib, Gtk, Window, box, button, gi, label, logo


def layout(tiles, selected):
    """Normalize real logical coordinates, including unequal and vertical splits."""
    boxes = [tile.rect for tile in tiles]
    x = min(r["x"] for r in boxes)
    y = min(r["y"] for r in boxes)
    width = max(r["x"] + r["width"] for r in boxes) - x
    height = max(r["y"] + r["height"] for r in boxes) - y
    for tile in tiles:
        r = tile.rect
        yield (
            (r["x"] - x) / max(width, 1),
            (r["y"] - y) / max(height, 1),
            r["width"] / max(width, 1),
            r["height"] / max(height, 1),
            tile.id == selected,
        )


def diagram(picture, tiles, selected):
    rects = list(layout(tiles, selected))

    def draw(widget, cr, w, h):
        ink = widget.get_color()
        for x, y, width, height, active in rects:
            cr.rectangle(
                2 + x * w, 2 + y * h, max(1, width * w - 4), max(1, height * h - 4)
            )
            cr.set_source_rgba(ink.red, ink.green, ink.blue, 0.27 if active else 0.08)
            cr.fill_preserve()
            cr.set_source_rgba(ink.red, ink.green, ink.blue, 0.94 if active else 0.45)
            cr.set_line_width(2 if active else 1)
            cr.stroke()

    picture.set_draw_func(draw)


def split_signature(group):
    return [(w.target, w.workspace, w.output) for w in group]


class Preview(Window):
    def __init__(self, bar, key, width, passive=False):
        self.bar, self.key_id, self.passive = bar, key, passive
        self.entries = []
        self.rows = []
        wins = bar.tasks.groups.get(key, [])
        if not wins:
            raise ValueError("No open windows")
        total = len(wins) + len({w.siblings for w in wins if w.siblings})
        super().__init__("preview", "Windows", min(width - 24, 20 + 222 * total), 176)
        self.strip = box(gap=6)
        frame = Gtk.ScrolledWindow(hexpand=True)
        frame.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        frame.set_child(self.strip)
        self.root.append(box(frame, style="cards"))
        self.update(wins)

    def update(self, windows):
        if not windows:
            self.finish()
            return
        live = {w.target: w for w in windows}
        # Leave an invalidated card disabled until dismissal. A release must never
        # land on the next client after a close or a move during a pointer grab.
        for win, group, card, title, desk, picture in self.entries:
            item = live.get(win.target)
            valid = item is not None
            if item and group:
                valid = split_signature(group) == split_signature(
                    workspace.group_for(item, self.bar.tasks.windows)
                )
            card.set_sensitive(valid)
            if not valid or not item:
                title.set_text("Split changed" if group else "Window closed")
                picture.set_visible(False)
                continue
            title.set_text(
                "Snap group"
                if group
                else (item.title or self.bar.catalog.title(self.key_id))
            )
            desk.set_text(self.location(item))
            picture.set_visible(True)
            diagram(
                picture,
                workspace.group_for(item, self.bar.tasks.windows) or (item,),
                item.id,
            )
        known = {w.target for w, g, *_ in self.entries if not g}
        groups = [split_signature(g) for _, g, *_ in self.entries if g]
        for win in windows:
            if win.target not in known:
                self.card(win, (), logo(self.bar.catalog, self.key_id, 19))
        for win in windows:
            group = workspace.group_for(win, self.bar.tasks.windows)
            if group and split_signature(group) not in groups:
                self.card(win, group, logo(self.bar.catalog, self.key_id, 19))
                groups.append(split_signature(group))

    @staticmethod
    def location(win):
        return "Scratchpad" if win.hidden else f"Workspace {win.workspace}"

    def card(self, win, group, image):
        title = label(
            "Snap group"
            if group
            else (win.title or self.bar.catalog.title(self.key_id)),
            "strong",
            True,
        )
        desk = label(self.location(win), "muted", True)
        caption = box(image, title, gap=6)
        if not group:
            caption.append(
                button(
                    "", lambda: self.select(win, (), True), "close", "X", "Close window"
                )
            )
        tiles = group or workspace.group_for(win, self.bar.tasks.windows) or (win,)
        body = button("", lambda: self.select(win, group), "flat")
        picture = Gtk.DrawingArea(content_width=160, content_height=72)
        picture.add_css_class("diagram")
        diagram(picture, tiles, win.id)
        body.set_child(box(picture, desk, vertical=True, gap=3))
        body.update_property([Gtk.AccessibleProperty.LABEL], [title.get_text()])
        card = box(caption, body, vertical=True, gap=3, style="thumbnail")
        card.set_size_request(216, -1)
        self.strip.append(card)
        self.entries.append((win, group, card, title, desk, picture))
        self.rows.append(body)

    def select(self, win, group, close=False):
        try:
            workspace.select_window(win, group, close=close)
        except (ValueError, RuntimeError) as error:
            self.bar.desktop.error(error)
        if not close:
            self.finish()

    def show(self):
        super().show()
        if not self.passive:
            self.rows[0].grab_focus()

    def key(self, _, key, code, state):
        if key in (Gdk.KEY_Left, Gdk.KEY_Right):
            rows = [b for b in self.rows if b.is_sensitive()]
            if rows:
                i = next((i for i, b in enumerate(rows) if b.has_focus()), 0)
                return rows[
                    (i + (1 if key == Gdk.KEY_Right else -1)) % len(rows)
                ].grab_focus()
        return super().key(_, key, code, state)

    def finish(self):
        if self.passive and self.bar.hover.view is self:
            self.bar.hover.view = None
        super().finish()


class Hover:
    """Only passive previews use the non-interactive keyboard mode of layer-shell."""

    def __init__(self, bar):
        self.bar = bar
        self.view = None
        self.timer = 0
        self.source = None
        self.inside = False

    def cancel(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0

    def clear(self):
        self.cancel()
        self.source = None
        self.inside = False
        if self.view:
            self.view.finish()
        return False

    def point(self, key, output, x):
        if self.bar.desktop.visible or self.bar.desktop.pending:
            return
        self.cancel()
        self.inside = False
        if self.view and self.source == (key, output):
            return
        self.source = key, output
        self.timer = GLib.timeout_add(
            75 if self.view else 340, self.open, key, output, x
        )

    def leave(self, key, output):
        if self.source == (key, output) and not self.inside:
            self.cancel()
            if self.view:
                self.timer = GLib.timeout_add(200, self.expire)

    def expire(self):
        self.timer = 0
        return self.clear()

    def open(self, key, output, x):
        self.timer = 0
        if self.bar.desktop.visible or not self.bar.tasks.groups.get(key):
            return self.clear()
        gi.require_version("Gtk4LayerShell", "1.0")
        layer = import_module("gi.repository.Gtk4LayerShell")
        if not layer.is_supported():
            return self.clear()
        screen = next(
            (
                m
                for m in Gdk.Display.get_default().get_monitors()
                if m.get_connector() == output
            ),
            None,
        )
        if not screen:
            return self.clear()
        width = screen.get_geometry().width
        if self.view:
            self.view.finish()
        self.view = Preview(self.bar, key, width, passive=True)
        window = self.view.win
        layer.init_for_window(window)
        layer.set_namespace(window, "framework-previews")
        layer.set_monitor(window, screen)
        layer.set_layer(window, layer.Layer.TOP)
        layer.set_keyboard_mode(window, layer.KeyboardMode.NONE)
        layer.set_anchor(window, layer.Edge.BOTTOM, True)
        layer.set_anchor(window, layer.Edge.LEFT, True)
        left = min(
            width - window.get_default_size()[0] - 10,
            x - window.get_default_size()[0] // 2,
        )
        layer.set_margin(window, layer.Edge.LEFT, max(10, left))
        # The transparent strip bridges the gap. A delayed Waybar leave may
        # arrive after the GTK4 enter on the other D-Bus connection.
        self.view.root.set_margin_bottom(11)

        def crossing(inside):
            if self.view is None or self.view.win != window:
                return
            self.inside = inside
            if inside:
                self.cancel()
            else:
                self.leave(key, output)

        motion = Gtk.EventControllerMotion()
        motion.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        motion.connect("enter", lambda *_: crossing(True))
        motion.connect("leave", lambda *_: crossing(False))
        window.add_controller(motion)
        self.view.show()
        return False
