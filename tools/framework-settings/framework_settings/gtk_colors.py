"""Edit colors in Config's existing private draft. Keep incomplete HEX input local."""

from . import palette
from .gtk_window import Gdk, GLib, Gtk, box, button, icon, label


def preview(view):
    prefs = view.s.values
    try:
        colors = palette.colors(
            view.s.repo / "settings", prefs["appearance.paper"], prefs
        )
        view.owner.paint(colors)
        return colors
    except (OSError, ValueError, KeyError) as error:
        view.notice(str(error))
        return palette.current()


def editor(view):
    prefs = view.s.values
    name = prefs["appearance.paper"]
    colors = preview(view)
    entries = {}
    caption = label(name.title(), "strong", True)
    message = label(
        "Preview here. Other surfaces update after applying and reopening.",
        "muted",
        True,
        True,
    )

    def select(preset):
        values = {"appearance.paper": preset}
        if preset == "monochrome":
            values.update(
                {
                    "appearance." + role: view.schema.defaults["appearance." + role]
                    for role in palette.ROLES
                }
            )
        try:
            view.s.edit(values)
        except (ValueError, OSError) as exc:
            view.notice(str(exc))
            return
        view.updated()

    def change(*_):
        fields = {key: entry.get_text().upper() for key, entry in entries.items()}
        try:
            candidate = palette.derive(**fields)
            view.s.edit(
                {
                    "appearance.paper": "custom",
                    **{"appearance." + k: v for k, v in fields.items()},
                }
            )
        except (ValueError, OSError) as exc:
            message.set_text(str(exc))
            view.apply.set_sensitive(False)
            return
        caption.set_text("Custom")
        for option in buttons:
            option.remove_css_class("current")
        view.apply.set_sensitive(True)
        view.discard.set_sensitive(True)
        view.status.set_text("Custom colors · draft")
        view.owner.paint({**colors, **candidate})
        if candidate["accentText"] != candidate["accent"]:
            message.set_text(
                "Accent kept. Text and focus outlines darken as needed for contrast."
            )
        else:
            message.set_text(
                "Preview here. Other surfaces update after applying and reopening."
            )

    def pick(entry):
        picker = Gtk.ColorDialog(with_alpha=False)
        rgba = Gdk.RGBA()
        if not rgba.parse(entry.get_text()):
            rgba.parse(colors["accent"])

        def done(dialog, result):
            view.busy = False
            try:
                color = dialog.choose_rgba_finish(result)
            except GLib.Error:
                return
            entry.set_text(
                "#"
                + "".join(
                    f"{round(c * 255):02X}"
                    for c in (color.red, color.green, color.blue)
                )
            )

        view.busy = True
        picker.choose_rgba(view.win, rgba, None, done)

    view.body.append(
        box(
            button("Appearance", lambda: view.go("appearance"), "flat", "ArrowLeft"),
            caption,
        )
    )
    buttons = box()
    for preset in palette.presets(view.s.repo / "settings"):
        buttons.append(
            button(
                preset.title(),
                lambda k=preset: select(k),
                "current" if name == preset else "",
            )
        )
    buttons.set_sensitive(not view.s.readonly)
    view.body.append(buttons)
    for role in palette.ROLES:
        entry = Gtk.Entry(text=colors[role].upper(), editable=not view.s.readonly)
        entries[role] = entry
        b = button("Choose", lambda e=entry: pick(e))
        b.set_sensitive(not view.s.readonly)
        chip = box(style="swatch")
        chip.add_css_class("ink" if role == "text" else role)
        view.body.append(
            box(chip, label(role.title(), expand=True), entry, b, style="card")
        )
    for entry in entries.values():
        entry.connect("changed", change)
    reset = button("Reset UI colors", lambda: select("monochrome"))
    reset.set_sensitive(not view.s.readonly)
    view.body.append(
        box(
            icon("Framework"),
            label("Preview", "strong", True),
            label("  Selection  ", "selection"),
            button("Sample", lambda: message.set_text("Button preview"), "primary"),
            style="card",
        )
    )
    view.body.append(message)
    view.body.append(reset)
