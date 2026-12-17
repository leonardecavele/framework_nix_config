"""Small menus are local to the view that opened them."""

from . import hardware
from .gtk_window import Gdk, Gtk, box, button, later

ACTIONS = {
    "lock": ("Lock", "Lock"),
    "suspend": ("Sleep", "Moon"),
    "hibernate": ("Hibernate", "Clock3"),
    "poweroff": ("Shut down", "Power"),
    "reboot": ("Restart", "RefreshCcw"),
}


def move(rows, key):
    rows = [row for row in rows if row.get_sensitive()]
    if not rows:
        return False
    current = next((i for i, row in enumerate(rows) if row.has_focus()), -1)
    target = {
        Gdk.KEY_Up: current - 1,
        Gdk.KEY_Down: current + 1,
        Gdk.KEY_Home: 0,
        Gdk.KEY_End: -1,
    }.get(key)
    return rows[target % len(rows)].grab_focus() if target is not None else False


def popup(view, trigger, options):
    view.dismiss_child()
    menu = Gtk.Popover(autohide=True, has_arrow=False, position=Gtk.PositionType.TOP)
    menu.set_parent(trigger)
    view.popup = menu
    panel = box(vertical=True, gap=0, style="fly")
    panel.set_size_request(192, -1)
    buttons = {}

    def invoke(action):
        menu.popdown()
        later(action)

    for title, image, action in options:
        b = button(title, lambda fn=action: invoke(fn), "nav", image)
        panel.append(b)
        buttons[title] = b
    menu.set_child(panel)

    def closed(*_):
        if view.popup is menu:
            view.popup = None
            if trigger.get_mapped():
                trigger.grab_focus()
        later(menu.unparent)

    menu.connect("closed", closed)
    keys = Gtk.EventControllerKey()
    keys.connect("key-pressed", lambda _, key, *args: move(buttons.values(), key))
    menu.add_controller(keys)
    menu.popup()
    return buttons


def power(view):
    trigger = button("Power", lambda: show(), "flat", "Power")

    def start(key):
        async def run():
            title = ACTIONS[key][0]
            if (
                key != "lock"
                and await view.review(
                    title + "?", "Save your work before continuing.", title
                )
                != "yes"
            ):
                return False
            hardware.power_action(key)
            return True

        view.task(run, lambda ok: view.finish() if ok else None)

    def show():
        rows = popup(
            view,
            trigger,
            [
                (title, image, lambda k=key: start(k))
                for key, (title, image) in ACTIONS.items()
            ],
        )

        def refresh(blocked):
            for key, (title, _) in ACTIONS.items():
                reason = "Read only" if view.readonly else blocked.get(key, "")
                rows[title].set_sensitive(not reason)
                rows[title].set_tooltip_text(reason or None)

        refresh(dict.fromkeys(ACTIONS, "Checking permissions…"))
        view.background(hardware.unavailable_power, refresh)

    return trigger
