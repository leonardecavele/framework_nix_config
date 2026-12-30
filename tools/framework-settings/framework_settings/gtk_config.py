"""Browse and edit the same typed draft used by the terminal settings browser."""

import os
import subprocess
from pathlib import Path

from . import files, gtk_updates, palette, register, resources
from .controls import page_for
from .deployment import OPERATIONS, Deployment, summary
from .gtk_window import Gdk, GLib, Gtk, Pango, Window, box, button, icon, label, link
from .model import changes
from .operations import info
from .storage import LIMIT
from .update_view import matches

ICONS = {
    "overview": "House",
    "updates": "RefreshCcw",
    "general": "Globe",
    "appearance": "Palette",
    "desktop": "Monitor",
    "taskbar": "Grid2x2",
    "terminal": "SquareTerminal",
    "keybindings": "Keyboard",
    "neovim": "Braces",
    "editors": "CodeXml",
    "applications": "AppWindow",
    "development": "Braces",
    "bootloader": "HardDrive",
    "system": "Gauge",
}


class Config(Window):
    editing_colors = False

    def __init__(self, s, section, app, embedded, w, h, owner):
        self.owner = owner
        self.readonly = s.readonly
        super().__init__(
            "config", "Framework Config", min(1160, w - 32), min(768, h - 30)
        )
        self.deployment = Deployment(self, s, embedded, self.authenticate)
        self.s = self.deployment.s
        self.schema = self.s.schema
        self.git = self.deployment.git
        self.ops = self.deployment.ops
        self.issues = self.deployment.issues
        self.app_filter = app
        self.shell(
            {
                key: (register.name(key) if key != "overview" else "Overview", svg)
                for key, svg in ICONS.items()
            }
        )
        self.nav["general"].add_css_class("group-start")
        self.nav["bootloader"].add_css_class("group-start")
        self.update_report = button(
            "Update report",
            lambda: self.task(self.deployment.update_report, self.updated),
            hint="Inspect versions, free space and the last backup",
        )
        self.discard = button("Discard", self.drop)
        self.apply = button(
            "Save & Apply   F2", lambda: self.deploy("apply"), "primary"
        )
        self.commands = box(
            button("Actions   F3", self.actions),
            self.discard,
            self.apply,
            self.update_report,
        )
        self.commands.set_halign(Gtk.Align.END)
        self.footer.append(self.commands)
        self.go(section)

    def adapt(self, *_):
        super().adapt()
        if hasattr(self, "commands"):
            self.fit_footer()

    def fit_footer(self):
        # The three commands and a normal status need about 33 em, including
        # padding. Use the applied size even before GTK has measured new labels.
        width = self.win.get_default_size()[0]
        if self.sidebar.get_visible():
            width -= self.sidebar.measure(Gtk.Orientation.HORIZONTAL, -1)[0]
        em = round(self.owner.prefs["appearance.size"] * 4 / 3)
        self.footer.set_orientation(
            Gtk.Orientation.VERTICAL if width < 33 * em else Gtk.Orientation.HORIZONTAL
        )

    def needs_reload(self, fresh):
        # A hidden editor can coexist with a terminal session. Never drop
        # a draft, including a partially typed color still local to its entry.
        s = self.s
        if s.saved != s.values or (
            self.editing_colors and not self.apply.get_sensitive()
        ):
            return False
        return (
            s.raw != fresh.raw
            or s.contract != fresh.contract
            or s.running_target != fresh.running_target
            or s.next_target != fresh.next_target
            or s.last_phase != fresh.last_phase
        )

    def authenticate(self):
        # Use the distribution's GTK askpass helper. sudo owns the password and timestamp.
        helper = os.environ.get("FRAMEWORK_ASKPASS")
        if (
            not helper
            or subprocess.run(
                ["sudo", "-A", "-v"],
                env={**os.environ, "SUDO_ASKPASS": helper},
                stdin=subprocess.DEVNULL,
                timeout=120,
                check=False,
            ).returncode
        ):
            raise ValueError("Authentication cancelled or refused")

    async def start_progress(self):
        def tick():
            if not self.busy:
                return False
            self.status.set_text(self.ops.status)
            return True

        timer = GLib.timeout_add(500, tick)
        return lambda: GLib.source_remove(timer)

    def close(self, *_):
        if self.busy:
            return True
        if self.s.saved == self.s.values:
            return super().close()

        async def confirm():
            choice = await self.review(
                "Close with unsaved changes?",
                "Keep a private recovery draft or discard it. F3 restores a saved draft.",
                "Keep draft",
                secondary="Discard",
            )
            if choice == "secondary":
                self.s.edit(self.s.saved)
            return choice

        self.task(confirm, lambda ok: self.finish() if ok else None)
        return True

    def key(self, _, key, code, state):
        if not self.busy and self.popup is None:
            if not self.content.get_visible():
                return super().key(_, key, code, state)
            actions = {
                Gdk.KEY_F1: lambda: self.navigate(page_for(self.page)),
                Gdk.KEY_F2: lambda: self.deploy("apply"),
                Gdk.KEY_F3: self.actions,
                Gdk.KEY_F8: lambda: self.deploy("build"),
                Gdk.KEY_F6: lambda: self.change(
                    "bootloader.theme"
                    if self.page == "bootloader"
                    else "appearance.wallpaper"
                ),
            }
            if self.page == "updates" and not self.query:
                if key in (Gdk.KEY_F2, Gdk.KEY_F6, Gdk.KEY_F8):
                    self.notice("Open preferences or use Actions   F3")
                    return True
                actions[Gdk.KEY_F5] = self.draw
            if key in actions:
                actions[key]()
                return True
        return super().key(_, key, code, state)

    def deploy(self, action):
        if self.apply.get_visible() and self.apply.get_sensitive():
            self.task(lambda: self.deployment.operation(action), self.updated)

    def drop(self):
        self.replace("Discard changes?", self.s.saved)

    def replace(self, title, new):
        async def confirm():
            diff = changes(self.s.values, new)
            if not diff:
                await self.review(title, "No differences")
            elif await self.review(title, summary(self.s.values, diff), "Update draft"):
                self.s.edit(diff)

        self.task(confirm, self.updated)

    def go(self, page):
        self.editing_colors = False
        super().go(page)

    def show(self):
        if self.page == "taskbar":
            self.draw()
        from .gtk_colors import preview

        preview(self)
        super().show()

    def edit_colors(self):
        self.editing_colors = True
        self.draw()
        self.frame.get_vadjustment().set_value(0)

    def updated(self, value=None, *, focus=None):
        self.issues = self.schema.issues(self.s.values)
        self.draw(focus)

    def report(self):
        self.task(
            lambda: self.review("Changes and validation", self.deployment.report()),
            self.updated,
        )

    def overview(self):
        s = self.s
        self.body.append(
            box(
                icon("Laptop"),
                box(
                    label(register.status(s), "strong", True, True),
                    label(str(s.repo), "muted", True),
                    vertical=True,
                    gap=4,
                ),
                button("Compare changes", self.report),
                style="card",
            )
        )
        self.body.append(gtk_updates.entry(lambda: self.go("updates")))
        self.body.append(label("Preferences", "section"))
        for key in self.schema.sections:
            title, detail, _, edited = register.overview(s, key)
            self.body.append(
                link(
                    title if edited == "—" else f"{title}   ·   {edited}",
                    lambda k=key: self.go(k),
                    ICONS[key],
                    detail,
                )
            )

    def draw(self, focus=None):
        if not hasattr(self, "apply"):
            return
        super().draw()
        s = self.s
        count = len(changes(s.saved, s.values))
        errors = sum(i.level == "error" for i in self.issues)
        section = self.page
        query = self.query
        updates = section == "updates" and not query
        self.apply.set_visible(not updates and not s.readonly)
        self.discard.set_visible(not updates and not s.readonly)
        self.update_report.set_visible(updates)
        self.fit_footer()
        self.apply.set_sensitive(not s.readonly)
        self.discard.set_sensitive(not s.readonly and count != 0)
        status = register.status(s)
        if errors:
            status = (
                f"{errors} validation error{'s' if errors != 1 else ''}   ·   {status}"
            )
        self.status.set_text(status)
        if updates:
            gtk_updates.draw(self)
            return
        if errors:
            self.body.append(
                link(
                    "Review validation errors",
                    self.report,
                    "Ban",
                    "Fix these settings before applying the draft.",
                )
            )
        if not query and section == "overview":
            self.overview()
            return
        if not query and section == "system":
            self.body.append(gtk_updates.entry(lambda: self.go("updates")))
        if not query and section == "taskbar":
            from .gtk_tasks import preferences

            preferences(self)
            return
        if not query and section == "desktop":
            self.body.append(
                link("Window shortcuts", lambda: self.go("keybindings"), "Keyboard")
            )
        if not query and section == "appearance":
            from . import gtk_colors

            if self.editing_colors:
                gtk_colors.editor(self)
                return
            gtk_colors.preview(self)
            self.hero()
            keys = [
                k
                for k in palette.VISUAL
                if k not in ("appearance.paper", "appearance.wallpaper")
                and k not in {"appearance." + r for r in palette.ROLES}
            ] + ["appearance.lock"]
        else:
            keys = self.schema.select(
                s.values,
                section,
                query,
                self.app_filter if section == "keybindings" and not query else "",
                advanced=True,
            )
        if not query and section == "bootloader":
            self.body.append(
                button(
                    "Preview and select theme",
                    lambda: self.change("bootloader.theme"),
                    "choice",
                    "HardDrive",
                )
            )
            self.body.append(
                button("Import local GRUB theme", lambda: self.import_asset("theme"))
            )
        if not query and section == "keybindings":
            self.body.append(
                link(
                    "Filter by application",
                    self.filter_apps,
                    "SlidersHorizontal",
                    self.app_filter or "All applications",
                )
            )
        if not query and section == "editors":
            self.editor_actions()
        if query:
            update_match = matches(query)
            self.search_summary(len(keys) + int(update_match))
            if update_match:
                self.body.append(gtk_updates.entry(lambda: self.go("updates")))
        elif not keys:
            self.body.append(label("No matching settings", "muted"))
        previous = "" if query else register.name(section)
        for k in keys:
            spec = self.schema.fields[k]
            group = spec.get("app", register.name(k.split(".")[0]))
            if section == "appearance" and not query:
                group = (
                    "Floating terminal"
                    if k.startswith(("terminal.float", "terminal.dense"))
                    else {
                        "terminal.size": "Terminal",
                        "terminal.opacity": "Terminal",
                        "appearance.font": "Terminal",
                        "appearance.bar": "Desktop",
                        "appearance.barHeight": "Desktop",
                        "appearance.motion": "Desktop",
                        "appearance.lock": "Desktop",
                    }.get(k, "Appearance")
                )
            if group != previous:
                self.body.append(label(group.title(), "section"))
                previous = group
            row = self.setting_row(k)
            self.body.append(row)
            if k == focus:
                row.grab_focus()
        if section == "appearance" and not query:
            self.body.append(
                button("Import local wallpaper", lambda: self.import_asset("wallpaper"))
            )
            self.body.append(
                button(
                    "Preview desktop defaults",
                    lambda: self.replace(
                        "Preview desktop defaults?",
                        palette.visual_defaults(self.schema.defaults, s.values),
                    ),
                )
            )

    def setting_row(self, k):
        s = self.s
        spec = self.schema.fields[k]
        value = register.value(s, s.values, k)
        dirty = s.saved[k] != s.values[k]
        title = spec["title"] + ("  ·  Edited" if dirty else "")
        b = button(f"{title}   {value}", lambda: self.change(k), "choice")
        text = box(label(title, "strong", True, True), vertical=True, gap=3)
        problem = next((i for i in self.issues if i.key == k), None)
        if problem:
            text.append(
                label(
                    f"{problem.level.title()}   ·   {problem.message}",
                    problem.level,
                    True,
                    True,
                )
            )
        elif dirty or s.active and s.active.get(k) != s.values[k]:
            text.append(
                label(
                    "Active  "
                    + register.value(s, s.active, k)
                    + "     Saved  "
                    + register.value(s, s.saved, k),
                    "muted",
                    True,
                )
            )
        elif spec.get("help"):
            text.append(label(spec["help"], "muted", True, True))
        value_label = label(value, "value")
        value_label.set_valign(Gtk.Align.CENTER)
        if len(value) > 18:
            value_label.set_width_chars(12)
            value_label.set_max_width_chars(21)
            value_label.set_ellipsize(Pango.EllipsizeMode.END)
            value_label.set_tooltip_text(value)
        row = box(text, value_label)
        if not s.readonly and not spec.get("native") and spec["type"] != "boolean":
            row.append(icon("ChevronRight"))
        if dirty:
            b.add_css_class("edited")
        b.set_child(row)
        b.set_tooltip_text(self.details(k))
        return b

    def hero(self):
        values = self.s.values
        swatches = box(gap=7)
        for style in ("accent", "surface", "ink"):
            color = box(style="swatch")
            color.add_css_class(style)
            swatches.append(color)
        name = (
            "Mars Express"
            if values["appearance.paper"] == "mars-express"
            else values["appearance.paper"].title()
        )
        header = box(
            label("Interface colors", "strong", True),
            label(name, "muted", True),
            swatches,
            vertical=True,
            gap=5,
        )
        image = Gtk.Picture()
        image.set_size_request(136, 82)
        image.set_content_fit(Gtk.ContentFit.COVER)
        wallpaper = values["appearance.wallpaper"]
        if wallpaper == "mars-express":
            image.set_filename("/etc/wallpapers/mars-express.jpg")
        else:
            folder = self.schema.local / wallpaper
            self.background(
                lambda: (
                    folder
                    / next(iter(resources.verify(folder, wallpaper, "wallpaper")))
                ),
                lambda path: image.set_filename(str(path)),
            )
        edit = button("Edit colors", self.edit_colors)
        edit.set_valign(Gtk.Align.CENTER)
        self.body.append(box(image, header, edit, style="card", gap=16))

        self.body.append(
            button(
                "Desktop wallpaper   ·   "
                + register.value(self.s, values, "appearance.wallpaper"),
                lambda: self.change("appearance.wallpaper"),
                "choice",
                "Palette",
            )
        )

    def details(self, key):
        s = self.s
        return (
            self.schema.fields[key].get("help", "")
            + "\n"
            + "\n".join(
                f"{name}    {register.value(s, values, key)}"
                for name, values in (
                    ("Default", self.schema.defaults),
                    ("Active", s.active),
                    ("Saved", s.saved),
                    ("Draft", s.values),
                    (
                        "Next boot",
                        s.scheduled
                        if s.profile_target or not s.profile_available
                        else s.active,
                    ),
                )
            )
        )

    def filter_apps(self):
        apps = sorted(
            {spec["app"] for spec in self.schema.fields.values() if "app" in spec}
        )

        def finish(choice):
            if choice:
                self.app_filter = "" if choice == "all" else choice
            self.draw()

        self.task(
            lambda: self.choose(
                "Application", {"all": "All applications"} | {k: k for k in apps}
            ),
            finish,
        )

    def change(self, key):
        self.task(lambda: self.edit(key), lambda _: self.updated(focus=key))

    async def edit(self, key):
        s = self.s
        spec = self.schema.fields[key]
        title = spec["title"]
        kind = spec["type"]
        old = s.values[key]
        if kind in ("theme", "wallpaper"):
            return await self.image(key, kind)
        if s.readonly or spec.get("native"):
            await self.review(title, self.details(key))
            return
        if "mime" in spec:
            heading, options = files.choices(spec, old)
            value = await self.choose(heading, options)
        elif kind == "choice":
            value = await self.choose(
                title,
                {
                    c: ("Current   ·   " if c == old else "") + c
                    for c in spec["choices"]
                },
            )
        elif kind == "boolean":
            value = not old
        else:
            text = self.details(key)
            if "min" in spec:
                text += f"\nRange    {spec['min']} – {spec['max']}"
            if kind == "binding":
                text += (
                    "\nSeparate shortcuts with commas. Empty removes optional bindings."
                )
            value = await self.review(
                title,
                text,
                "Update draft",
                ", ".join(old) if isinstance(old, list) else str(old),
            )
            if value is None:
                return
            if kind == "integer":
                value = int(value)
            elif kind == "number":
                value = float(value)
            elif kind == "binding":
                value = [k.strip() for k in value.split(",") if k.strip()]
        if value is not None:
            self.schema.check(key, value)
            if kind == "binding":
                issues = self.schema.issues(s.values | {key: value})
                if issues and not await self.review(
                    "Check shortcuts", "\n".join(map(str, issues)), "Keep in draft"
                ):
                    return
            s.edit({key: value})

    async def image(self, key, kind):
        theme = kind == "theme"
        choices = (
            {slug: m["name"] for slug, m in self.schema.themes.items()}
            if theme
            else {"mars-express": "Mars Express"}
        )
        for path in sorted(self.schema.local.glob("local-*")):
            if (
                resources.LOCAL.fullmatch(path.name)
                and (path / "theme.txt").exists() == theme
            ):
                choices[path.name] = "Local " + path.name[6:16]
        while True:
            slug = await self.choose(self.schema.fields[key]["title"], choices)
            if not slug:
                return
            if slug.startswith("local-"):
                folder = self.schema.local / slug
                data = resources.verify(folder, slug, kind)
                image = None if theme else folder / next(iter(data))
            else:
                image = (
                    resources.thumbnail(slug, self.s.values["bootloader.particle"])
                    if theme
                    else Path("/etc/wallpapers/mars-express.jpg")
                )
            text = (
                self.details(key)
                if not image
                else (
                    "Applies on the next boot."
                    if theme
                    else "The palette stays unchanged."
                )
            )
            choice = await self.dialog(
                lambda done, name=choices[slug], text=text, image=image: self.form(
                    done,
                    name,
                    text,
                    actions={"yes": "Use in draft"} if not self.s.readonly else {},
                    preview=image,
                )
            )
            if choice:
                self.s.edit({key: slug})
                return

    def import_asset(self, kind):
        async def run():
            self.s.writable()
            directory = False
            if kind == "theme":
                choice = await self.choose(
                    "Import theme", {"file": "Archive", "folder": "Directory"}
                )
                if not choice:
                    return
                directory = choice == "folder"
            path = await self.pick("Import " + kind, directory)
            if path and await self.review(
                "Import local asset?",
                f"{path}\nOnly import trusted public assets. They enter the Nix store. Keep a separate backup. Git ignores imports.",
                "Import",
            ):
                slug = resources.install(path, self.schema.local, kind)
                self.s.edit(
                    {
                        "bootloader.theme"
                        if kind == "theme"
                        else "appearance.wallpaper": slug
                    }
                )

        self.task(run, self.updated)

    def actions(self, selected=None):
        async def run():
            actions = {
                "updates": "Framework Update",
                "report": "Changes and validation",
                "info": "System information",
                "logs": "Previous operations",
                "history": "Preference history",
            }
            if not self.s.readonly:
                actions |= self.deployment.operations() | {
                    "recover": "Recover draft",
                    "import": "Import preferences",
                    "export": "Export portable preferences",
                }
                if self.page in self.schema.sections or self.page == "overview":
                    actions["defaults"] = (
                        "Reset all preferences"
                        if self.page == "overview"
                        else "Reset section"
                    )
                if self.git.pending.is_file():
                    actions["retry"] = "Retry pending push"
                elif self.ops.verified:
                    actions["publish"] = "Review commit and push"
            key = selected or await self.choose("Actions", actions)
            if key == "updates":
                return key
            elif key in OPERATIONS:
                await self.deployment.operation(key)
            elif key == "report":
                await self.review("Changes", self.deployment.report())
            elif key == "info":
                await self.review("System information", info(self.s.repo))
            elif key == "publish":
                await self.deployment.publish()
            elif key == "retry":
                sha = resources.regular(self.git.pending, 128).decode()
                if await self.review(
                    "Retry push", f"Publish {sha} to origin/main?", "Push"
                ):
                    self.git.push(sha)
                    self.notice("Pushed to main")
            elif key in ("recover", "logs"):
                paths = (
                    self.s.drafts()
                    if key == "recover"
                    else sorted(self.s.state.glob("*.log"), reverse=True)
                )
                name = await self.choose(
                    actions[key], {path.name: path.name for path in paths}
                )
                if name:
                    p = self.s.state / name
                    if key == "logs":
                        await self.deployment.show_log(p)
                    else:
                        await self.restore(self.s.imported(resources.regular(p, LIMIT)))
            elif key == "history":
                revision = await self.choose("History", self.git.history())
                if revision:
                    await self.restore(self.s.imported(self.git.version(revision)))
            elif key == "export":
                await self.deployment.export()
            elif key == "import":
                path = await self.pick("Import preferences")
                if path:
                    await self.restore(
                        self.s.imported(resources.regular(path, LIMIT, importing=True))
                    )
            elif key == "defaults":
                await self.restore(
                    self.s.reset("" if self.page == "overview" else self.page)
                )

        self.task(run, lambda page: self.go(page) if page else self.updated())

    async def restore(self, new):
        if await self.review(
            "Compare preferences",
            summary(self.s.values, new),
            "" if self.s.readonly else "Update draft",
        ):
            self.s.edit(new)

    async def reapply(self):
        from . import jetbrains

        packages = jetbrains.installed()
        if not packages:
            await self.review(
                "Editors", "No JetBrains IDE installed in this generation."
            )
            return
        if await self.review(
            "Reapply light appearance",
            "Close these installed IDEs first. Their appearance files will be backed up locally.\n\n"
            + ", ".join(sorted(packages)),
            "Reapply",
        ):
            results = [
                f"{name} · {jetbrains.prepare(root, reapply=True)}"
                for name, root in packages.items()
            ]
            await self.review("Editors", "\n".join(results))

    def editor_actions(self):
        if not self.s.readonly:
            self.body.append(
                button("Reapply light appearance", lambda: self.task(self.reapply))
            )
        self.body.append(
            button(
                "IdeaVim mappings",
                lambda: self.task(
                    lambda: self.review(
                        "IdeaVim", Path("/etc/framework/ideavimrc").read_text()
                    )
                ),
            )
        )
