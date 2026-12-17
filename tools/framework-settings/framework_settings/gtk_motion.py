"""Slide the launcher content inside one fixed, clipped Wayland surface."""

from importlib import import_module

from .gtk_window import GLib, Gtk
from .motion import Slide

Graphene = import_module("gi.repository.Graphene")
cairo = import_module("cairo")


class LauncherFrame(Gtk.Box):
    def __init__(self, content, finish):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.set_overflow(Gtk.Overflow.HIDDEN)
        self.append(content)
        content.set_vexpand(True)
        self.slide = Slide()
        self.finish = finish
        self.tick = 0

    def do_snapshot(self, snapshot):
        if self.slide.value <= 0:
            return
        snapshot.save()
        point = Graphene.Point()
        point.init(0, 112 * (1 - self.slide.value))
        snapshot.translate(point)
        snapshot.push_opacity(self.slide.value)
        Gtk.Box.do_snapshot(self, snapshot)
        snapshot.pop()
        snapshot.restore()

    def play(self, visible):
        self.stop()
        self.slide.to(visible, GLib.get_monotonic_time())
        self.set_sensitive(visible)
        surface = self.get_root().get_surface()
        if surface:
            surface.set_input_region(None if visible else cairo.Region())
        self.tick = self.add_tick_callback(self.frame)

    def stop(self):
        if self.tick:
            self.remove_tick_callback(self.tick)
            self.tick = 0

    def frame(self, widget, clock):
        moving = self.slide.advance(clock.get_frame_time())
        self.queue_draw()
        if not moving:
            self.tick = 0
            if not self.slide.target:
                self.finish()
        return moving
