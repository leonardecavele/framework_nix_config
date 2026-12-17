/* GTK3 stays in Waybar. The resident GTK4 application owns window identities. */
#include <waybar_cffi_module.h>
#include <string.h>

const size_t wbcffi_version = 1;

typedef struct {
    GtkWidget *box;
    GActionGroup *actions;
    GHashTable *buttons;
    char *output;
    const char *channel;
    int capacity;
    guint frame;
    gint64 menu_deadline;
    gboolean windows, animate;
} Panel;

typedef struct {
    Panel *panel;
    GtkWidget *button, *canvas, *badge, *label;
    const char *action;
    char *key, *image, *state, *tip;
    GdkPixbuf *pixbuf;
    guint pressed, tick;
    gboolean used, hovering, opened;
    double line, target, from, scale, initial;
    gint64 line_start, scale_start, release;
} Task;

static void style(GtkWidget *widget, const char *name, gboolean on) {
    GtkStyleContext *css = gtk_widget_get_style_context(widget);
    if (on) gtk_style_context_add_class(css, name);
    else gtk_style_context_remove_class(css, name);
}

static void send(Task *t, const char *action) {
    /* The bar may map before the resident application exports its actions. */
    if (g_str_equal(action, "menu") && !g_action_group_has_action(t->panel->actions, "bar")) {
        t->panel->menu_deadline = g_get_monotonic_time() + 5 * G_TIME_SPAN_SECOND;
        return;
    }
    int x = 0, y = 0;
    gtk_widget_translate_coordinates(t->button, gtk_widget_get_toplevel(t->button),
        gtk_widget_get_allocated_width(t->button) / 2, 0, &x, &y);
    g_action_group_activate_action(t->panel->actions, "bar",
        g_variant_new("(sssi)", action, t->key, t->panel->output, x));
}

static gboolean menu(Task *t) {
    return g_str_equal(t->action, "menu");
}

static gboolean draw(GtkWidget *canvas, cairo_t *cr, Task *t) {
    double x = gtk_widget_get_allocated_width(canvas) / 2.0;
    double h = gtk_widget_get_allocated_height(canvas);
    if (t->pixbuf) {
        double angle = 0, scale = t->scale;
        if (t->release) {
            double u = CLAMP((g_get_monotonic_time() - t->release) / 267000., 0, 1);
            angle = u < .42 ? -8 + 12 * u / .42 : 4 * (1 - u) / .58;
            scale += .05 * (u < .42 ? u / .42 : (1 - u) / .58);
        }
        cairo_save(cr);
        cairo_translate(cr, x, h / 2);
        cairo_rotate(cr, angle * G_PI / 180);
        double factor = scale / gtk_widget_get_scale_factor(canvas);
        cairo_scale(cr, factor, factor);
        gdk_cairo_set_source_pixbuf(cr, t->pixbuf, -gdk_pixbuf_get_width(t->pixbuf) / 2.,
                                   -gdk_pixbuf_get_height(t->pixbuf) / 2.);
        cairo_paint(cr);
        cairo_restore(cr);
    }
    if (t->line > 1) {
        GdkRGBA color;
        GtkStyleContext *css = gtk_widget_get_style_context(canvas);
        gtk_style_context_get_color(css, gtk_style_context_get_state(css), &color);
        gdk_cairo_set_source_rgba(cr, &color);
        cairo_set_line_width(cr, 3);
        cairo_set_line_cap(cr, CAIRO_LINE_CAP_ROUND);
        double half = MAX(0.1, (t->line - 3) / 2);
        cairo_move_to(cr, x - half, h - 2.5);
        cairo_line_to(cr, x + half, h - 2.5);
        cairo_stroke(cr);
    }
    return FALSE;
}

static double progress(gint64 now, gint64 start, double duration) {
    double rest = 1 - CLAMP((now - start) / duration, 0., 1.);
    return 1 - rest * rest * rest;
}

static gboolean tick(GtkWidget *widget, GdkFrameClock *clock, gpointer data) {
    Task *t = data;
    gint64 now = gdk_frame_clock_get_frame_time(clock);
    double line = progress(now, t->line_start, 167000.);
    double scale = progress(now, t->scale_start, 83000.);
    t->line = t->from + (t->target - t->from) * line;
    t->scale = t->initial + ((t->pressed ? .86 : 1.) - t->initial) * scale;
    if (now - t->release >= 267000) t->release = 0;
    gtk_widget_queue_draw(widget);
    if (line < 1 || scale < 1 || t->release) return G_SOURCE_CONTINUE;
    t->tick = 0;
    return G_SOURCE_REMOVE;
}

static void animate(Task *t) {
    if (!t->canvas) return;
    if (!t->panel->animate) {
        t->line = t->target;
        t->release = 0;
        gtk_widget_queue_draw(t->canvas);
    } else if (!t->tick) {
        t->tick = gtk_widget_add_tick_callback(t->canvas, tick, t, NULL);
    }
}

static void load_icon(Task *t, const char *image) {
    if (g_strcmp0(t->image, image) == 0) return;
    g_free(t->image);
    t->image = g_strdup(image);
    g_clear_object(&t->pixbuf);
    GtkIconTheme *theme = gtk_icon_theme_get_default();
    int scale = gtk_widget_get_scale_factor(t->canvas);
    int size = g_str_equal(t->action, "open") || menu(t) ? 27 : 21;
    g_autoptr(GIcon) icon = g_icon_new_for_string(image, NULL);
    g_autoptr(GtkIconInfo) info = icon ? gtk_icon_theme_lookup_by_gicon_for_scale(
        theme, icon, size, scale, GTK_ICON_LOOKUP_FORCE_SIZE) : NULL;
    if (info) t->pixbuf = gtk_icon_info_load_icon(info, NULL);
    if (!t->pixbuf) t->pixbuf = gtk_icon_theme_load_icon_for_scale(
        theme, "application-x-executable", size, scale, GTK_ICON_LOOKUP_FORCE_SIZE, NULL);
    gtk_widget_queue_draw(t->canvas);
}

static void rescale(GtkWidget *canvas, GParamSpec *spec, Task *t) {
    g_autofree char *image = g_steal_pointer(&t->image);
    if (image) load_icon(t, image);
}

static void pressure(Task *t, guint button) {
    if (t->pressed == button) return;
    t->pressed = button;
    t->scale_start = g_get_monotonic_time();
    t->initial = t->scale;
    t->release = 0;
    style(t->button, "pressed", button != 0);
    animate(t);
}

static gboolean press(GtkWidget *w, GdkEventButton *e, Task *t) {
    if (e->type == GDK_BUTTON_PRESS && !t->pressed &&
        (e->button == 1 || (e->button == 3 && g_str_equal(t->action, "open"))))
        pressure(t, e->button);
    return TRUE;
}

static gboolean release(GtkWidget *w, GdkEventButton *e, Task *t) {
    if (t->pressed != e->button) return TRUE;
    pressure(t, 0);
    if (e->x < 0 || e->y < 0 || e->x >= gtk_widget_get_allocated_width(w) ||
        e->y >= gtk_widget_get_allocated_height(w)) return TRUE;
    if (menu(t) && t->panel->animate) t->release = g_get_monotonic_time();
    send(t, e->button == 3 ? "context" : t->action);
    return TRUE;
}

static gboolean crossing(GtkWidget *w, GdkEventCrossing *event, Task *t) {
    if (event->detail == GDK_NOTIFY_INFERIOR) return FALSE;
    gboolean enter = event->type == GDK_ENTER_NOTIFY;
    if (!enter) pressure(t, 0);
    if (t->opened && t->hovering != enter) send(t, enter ? "hover" : "leave");
    t->hovering = enter;
    return FALSE;
}

static gboolean cancel(GtkWidget *w, GdkEventGrabBroken *event, Task *t) {
    pressure(t, 0);
    return FALSE;
}

static gboolean keyboard(GtkWidget *w, GdkEventKey *event, Task *t) {
    if (event->keyval == GDK_KEY_Up && t->opened) send(t, "choose");
    else if (event->keyval == GDK_KEY_Menu && g_str_equal(t->action, "open")) send(t, "context");
    else if (event->keyval == GDK_KEY_Return || event->keyval == GDK_KEY_space ||
             event->keyval == GDK_KEY_KP_Enter) send(t, t->action);
    else return FALSE;
    return TRUE;
}

static void destroy(gpointer value) {
    Task *t = value;
    if (t->canvas) {
        if (t->tick) gtk_widget_remove_tick_callback(t->canvas, t->tick);
        g_signal_handlers_disconnect_by_data(t->canvas, t);
        g_object_unref(t->canvas);
    }
    g_signal_handlers_disconnect_by_data(t->button, t);
    gtk_widget_destroy(t->button);
    g_object_unref(t->button);
    g_clear_object(&t->pixbuf);
    g_free(t->key);
    g_free(t->state);
    g_free(t->tip);
    g_free(t->image);
    g_free(t);
}

static Task *button(Panel *p, const char *key, const char *action, int index) {
    Task *t = g_hash_table_lookup(p->buttons, key);
    if (!t) {
        t = g_new0(Task, 1);
        t->initial = t->scale = 1;
        t->panel = p;
        t->action = action;
        t->key = g_strdup(key);
        GtkWidget *w = t->button = gtk_button_new();
        gtk_button_set_relief(GTK_BUTTON(w), GTK_RELIEF_NONE);
        style(w, "task", TRUE);
        style(w, action, TRUE);
        gtk_widget_add_events(w, GDK_ENTER_NOTIFY_MASK | GDK_LEAVE_NOTIFY_MASK |
                               GDK_BUTTON_PRESS_MASK | GDK_BUTTON_RELEASE_MASK);
        g_signal_connect(w, "button-press-event", G_CALLBACK(press), t);
        g_signal_connect(w, "button-release-event", G_CALLBACK(release), t);
        g_signal_connect(w, "enter-notify-event", G_CALLBACK(crossing), t);
        g_signal_connect(w, "leave-notify-event", G_CALLBACK(crossing), t);
        g_signal_connect(w, "grab-broken-event", G_CALLBACK(cancel), t);
        g_signal_connect(w, "key-press-event", G_CALLBACK(keyboard), t);
        if (g_str_equal(action, "search") || g_str_equal(action, "calendar")) {
            t->label = gtk_label_new("");
            gtk_label_set_justify(GTK_LABEL(t->label), GTK_JUSTIFY_RIGHT);
            gtk_container_add(GTK_CONTAINER(w), t->label);
        } else if (!g_str_equal(action, "edge")) {
            GtkWidget *overlay = gtk_overlay_new();
            t->canvas = gtk_drawing_area_new();
            gtk_container_add(GTK_CONTAINER(overlay), t->canvas);
            g_object_ref(t->canvas);
            gtk_container_add(GTK_CONTAINER(w), overlay);
            g_signal_connect(t->canvas, "draw", G_CALLBACK(draw), t);
            g_signal_connect(t->canvas, "notify::scale-factor", G_CALLBACK(rescale), t);
            t->badge = gtk_label_new("");
            style(t->badge, "badge", TRUE);
            gtk_widget_set_halign(t->badge, GTK_ALIGN_END);
            gtk_widget_set_valign(t->badge, GTK_ALIGN_START);
            gtk_overlay_add_overlay(GTK_OVERLAY(overlay), t->badge);
            gtk_overlay_set_overlay_pass_through(GTK_OVERLAY(overlay), t->badge, TRUE);
            gtk_widget_set_no_show_all(t->badge, TRUE);
        }
        gtk_box_pack_start(GTK_BOX(p->box), w, FALSE, FALSE, 0);
        g_object_ref(w);
        gtk_widget_show_all(w);
        g_hash_table_insert(p->buttons, g_strdup(key), t);
    }
    t->used = TRUE;
    int position;
    gtk_container_child_get(GTK_CONTAINER(p->box), t->button, "position", &position, NULL);
    if (position != index) gtk_box_reorder_child(GTK_BOX(p->box), t->button, index);
    return t;
}

static void describe(Task *t, const char *title) {
    const char *tip = t->opened ? NULL : title;
    AtkObject *accessible = gtk_widget_get_accessible(t->button);
    if (g_strcmp0(atk_object_get_name(accessible), title) != 0) atk_object_set_name(accessible, title);
    if (g_strcmp0(t->tip, tip) == 0) return;
    g_free(t->tip);
    t->tip = g_strdup(tip);
    gtk_widget_set_tooltip_text(t->button, tip);
}

static void update(Task *t, const char *title, const char *image, const char *state, const char *badge) {
    load_icon(t, image);
    if (g_strcmp0(t->state, state) != 0) {
        if (t->state) style(t->button, t->state, FALSE);
        g_free(t->state);
        t->state = g_strdup(state);
        style(t->button, state, TRUE);
        t->opened = g_str_equal(state, "open") || g_str_equal(state, "active");
        t->from = t->line;
        t->target = !t->opened ? 0 : g_str_equal(state, "active") ? 19 : 7;
        t->line_start = g_get_monotonic_time();
        animate(t);
    }
    describe(t, title);
    if (!g_str_equal(gtk_label_get_text(GTK_LABEL(t->badge)), badge)) {
        gtk_label_set_text(GTK_LABEL(t->badge), badge);
        gtk_widget_set_visible(t->badge, *badge != 0);
    }
}

static gboolean unused(gpointer key, gpointer value, gpointer data) {
    return !((Task *)value)->used;
}

static void sync_tasks(Panel *p, GVariant *value) {
    GHashTableIter iter;
    gpointer item;
    g_hash_table_iter_init(&iter, p->buttons);
    while (g_hash_table_iter_next(&iter, NULL, &item)) ((Task *)item)->used = FALSE;
    int i = 0;
    if (!p->windows) {
        Task *start = button(p, "!start", "menu", i++);
        load_icon(start, "/etc/framework/icons/Framework.svg");
        describe(start, "Framework menu");
        Task *search = button(p, "!search", "search", i++);
        gtk_label_set_xalign(GTK_LABEL(search->label), 0);
        style(search->button, "icon-only", p->capacity < 4);
        gtk_widget_set_valign(search->button, GTK_ALIGN_CENTER);
        const char *text = p->capacity < 4 ? "" : "Search";
        if (!g_str_equal(gtk_label_get_text(GTK_LABEL(search->label)), text))
            gtk_label_set_text(GTK_LABEL(search->label), text);
        describe(search, "Search apps, projects and settings");
    }
    if (value && g_variant_is_of_type(value, G_VARIANT_TYPE("a(sssss)"))) {
        GVariantIter rows;
        const char *key, *title, *image, *state, *badge;
        g_variant_iter_init(&rows, value);
        int count = 0;
        while (g_variant_iter_next(&rows, "(&s&s&s&s&s)", &key, &title, &image, &state, &badge)) {
            if (g_str_equal(key, "!window")) {
                if (p->windows) {
                    Task *t = button(p, key, "mode", i++);
                    g_free(t->key);
                    t->key = g_strdup(title);
                    load_icon(t, g_str_equal(state, "tile") ? "/etc/framework/icons/Columns2.svg" :
                                                              "/etc/framework/icons/ArrowLeftRight.svg");
                    describe(t, badge);
                    gtk_widget_set_sensitive(t->button, *title && g_str_equal(image, p->output));
                }
            } else if (!p->windows) {
                if (++count > p->capacity) {
                    Task *more = button(p, "!more", "more", i++);
                    describe(more, "More apps");
                    load_icon(more, "/etc/framework/icons/Ellipsis.svg");
                    break;
                }
                update(button(p, key, "open", i++), title, image, state, badge);
            }
        }
    }
    g_hash_table_foreach_remove(p->buttons, unused, NULL);
}

static gboolean render(GtkWidget *widget, GdkFrameClock *clock, gpointer data) {
    Panel *p = data;
    p->frame = 0;
    g_autoptr(GVariant) value = g_action_group_get_action_state(p->actions, p->channel);
    if (g_str_equal(p->channel, "clock")) {
        if (value && g_variant_is_of_type(value, G_VARIANT_TYPE_STRING)) {
            Task *time = g_hash_table_lookup(p->buttons, "!time");
            gtk_label_set_text(GTK_LABEL(time->label), g_variant_get_string(value, NULL));
        }
    } else sync_tasks(p, value);
    return G_SOURCE_REMOVE;
}

static void queue(GActionGroup *group, const char *name, Panel *p) {
    if (g_str_equal(name, p->channel) && !p->frame)
        p->frame = gtk_widget_add_tick_callback(p->box, render, p, NULL);
}

static void added(GActionGroup *group, const char *name, Panel *p) {
    if (p->menu_deadline && g_str_equal(name, "bar")) {
        Task *start = g_hash_table_lookup(p->buttons, "!start");
        if (start && g_get_monotonic_time() < p->menu_deadline) send(start, "menu");
        p->menu_deadline = 0;
    }
    queue(group, name, p);
}

static void changed(GActionGroup *group, const char *name, GVariant *value, Panel *p) {
    queue(group, name, p);
}

void *wbcffi_init(const wbcffi_init_info *info, const wbcffi_config_entry *entries, size_t n) {
    g_autoptr(GDBusConnection) bus = g_bus_get_sync(G_BUS_TYPE_SESSION, NULL, NULL);
    if (!bus) return NULL;
    Panel *p = g_new0(Panel, 1);
    p->capacity = 6;
    p->channel = "tasks";
    g_object_get(gtk_settings_get_default(), "gtk-enable-animations", &p->animate, NULL);
    for (size_t i = 0; i < n; i++) {
        const char *key = entries[i].key, *v = entries[i].value;
        if (g_str_equal(key, "monitor")) p->output = g_strdup(v);
        if (g_str_equal(key, "capacity")) p->capacity = atoi(v);
        if (g_str_equal(key, "mode")) {
            p->windows = g_str_equal(v, "windows");
            if (g_str_equal(v, "clock")) p->channel = "clock";
        }
        if (g_str_equal(key, "motion") && g_str_equal(v, "off")) p->animate = FALSE;
    }
    if (!p->output) p->output = g_strdup("");
    p->buttons = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, destroy);
    p->box = g_object_ref_sink(gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0));
    gtk_widget_set_valign(p->box, GTK_ALIGN_CENTER);
    gtk_widget_set_hexpand(p->box, FALSE);
    gtk_container_add(info->get_root_widget(info->obj), p->box);
    gtk_widget_show(p->box);
    p->actions = G_ACTION_GROUP(g_dbus_action_group_get(bus, "org.framework.Desktop",
                                                       "/org/framework/Desktop"));
    if (g_str_equal(p->channel, "clock")) {
        describe(button(p, "!time", "calendar", 0), "Calendar");
        Task *settings = button(p, "!settings", "settings", 1);
        load_icon(settings, "/etc/framework/icons/Settings.svg");
        describe(settings, "Settings");
        describe(button(p, "!edge", "edge", 2), "Show desktop or return");
    } else sync_tasks(p, NULL);
    g_signal_connect(p->actions, "action-added", G_CALLBACK(added), p);
    g_signal_connect(p->actions, "action-removed", G_CALLBACK(queue), p);
    g_signal_connect(p->actions, "action-state-changed", G_CALLBACK(changed), p);
    queue(p->actions, p->channel, p);
    return p;
}

void wbcffi_deinit(void *instance) {
    Panel *p = instance;
    if (!p) return;
    g_signal_handlers_disconnect_by_data(p->actions, p);
    if (p->frame) gtk_widget_remove_tick_callback(p->box, p->frame);
    g_hash_table_unref(p->buttons);
    gtk_widget_destroy(p->box);
    g_object_unref(p->box);
    g_object_unref(p->actions);
    g_free(p->output);
    g_free(p);
}
