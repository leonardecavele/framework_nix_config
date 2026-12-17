/* Waybar owns the GTK3 widgets. The GTK4 session publishes immutable task lists.
 * No window titles, command lines or shell commands cross this interface. */
#include <waybar_cffi_module.h>

const size_t wbcffi_version = 1;

typedef struct {
    GtkWidget *box;
    GActionGroup *actions;
    char *output;
    int capacity;
    gboolean windows;
} Panel;

static void style(GtkWidget *widget, const char *name) {
    gtk_style_context_add_class(gtk_widget_get_style_context(widget), name);
}

static gboolean press(GtkWidget *button, GdkEventButton *event, Panel *panel) {
    if (event->type != GDK_BUTTON_PRESS || (event->button != 1 && event->button != 3))
        return FALSE;
    const char *key = g_object_get_data(G_OBJECT(button), "target");
    const char *kind = g_object_get_data(G_OBJECT(button), "action");
    if (event->button == 3) {
        if (g_strcmp0(kind, "open") != 0) return TRUE;
        kind = "context";
    }
    int x = 0, y = 0;
    gtk_widget_translate_coordinates(button, gtk_widget_get_toplevel(button),
                                     gtk_widget_get_allocated_width(button) / 2, 0, &x, &y);
    g_action_group_activate_action(panel->actions, "bar",
        g_variant_new("(sssi)", kind, key, panel->output, x));
    return TRUE;
}

static GtkWidget *add(Panel *panel, const char *kind, const char *key, const char *tip) {
    GtkWidget *button = gtk_button_new();
    style(button, "task");
    style(button, kind);
    gtk_widget_set_tooltip_text(button, tip);
    g_object_set_data_full(G_OBJECT(button), "target", g_strdup(key), g_free);
    g_object_set_data(G_OBJECT(button), "action", (void *)kind);
    g_signal_connect(button, "button-press-event", G_CALLBACK(press), panel);
    gtk_container_add(GTK_CONTAINER(panel->box), button);
    return button;
}

static void indicator(GtkWidget *stack, const char *name, const char *text,
                      GtkAlign horizontal, GtkAlign vertical) {
    GtkWidget *mark = gtk_label_new(text);
    style(mark, name);
    gtk_widget_set_halign(mark, horizontal);
    gtk_widget_set_valign(mark, vertical);
    gtk_overlay_add_overlay(GTK_OVERLAY(stack), mark);
}

static void remove_child(GtkWidget *child, gpointer unused) {
    gtk_widget_destroy(child);
}

static void draw(GActionGroup *group, const char *name, Panel *panel) {
    if (!g_str_equal(name, "tasks")) return;
    g_autoptr(GVariant) value = g_action_group_get_action_state(group, name);
    gtk_container_foreach(GTK_CONTAINER(panel->box), remove_child, NULL);
    if (!value || !g_variant_is_of_type(value, G_VARIANT_TYPE("a(sssss)"))) return;
    GVariantIter items;
    g_variant_iter_init(&items, value);
    const char *key, *title, *image, *state, *badge;
    int count = 0;
    while (g_variant_iter_next(&items, "(&s&s&s&s&s)", &key, &title, &image, &state, &badge)) {
        if (g_str_equal(key, "!window")) {
            if (panel->windows) {
                GtkWidget *b = add(panel, "mode", title, badge);
                style(b, state);
                gtk_widget_set_sensitive(b, *title && g_str_equal(image, panel->output));
            }
            continue;
        }
        if (panel->windows) continue;
        if (++count > panel->capacity) {
            add(panel, "more", "", "More apps");
            break;
        }
        GtkWidget *button = add(panel, "open", key, title);
        style(button, state);
        GtkWidget *stack = gtk_overlay_new();
        gtk_container_add(GTK_CONTAINER(button), stack);
        g_autoptr(GIcon) icon = g_icon_new_for_string(image, NULL);
        GtkWidget *logo = icon ? gtk_image_new_from_gicon(icon, GTK_ICON_SIZE_BUTTON)
                               : gtk_image_new_from_icon_name("application-x-executable", GTK_ICON_SIZE_BUTTON);
        gtk_image_set_pixel_size(GTK_IMAGE(logo), 27);
        gtk_container_add(GTK_CONTAINER(stack), logo);
        if (!g_str_equal(state, "closed"))
            indicator(stack, "line", "", GTK_ALIGN_CENTER, GTK_ALIGN_END);
        if (*badge) indicator(stack, "badge", badge, GTK_ALIGN_END, GTK_ALIGN_START);
    }
    gtk_widget_show_all(panel->box);
}

static void changed(GActionGroup *group, const char *name, GVariant *value, Panel *panel) {
    draw(group, name, panel);
}

void *wbcffi_init(const wbcffi_init_info *info, const wbcffi_config_entry *entries, size_t n) {
    g_autoptr(GDBusConnection) bus = g_bus_get_sync(G_BUS_TYPE_SESSION, NULL, NULL);
    if (!bus) return NULL;
    Panel *p = g_new0(Panel, 1);
    p->capacity = 6;
    const char *output = "";
    for (size_t i = 0; i < n; i++) {
        const char *key = entries[i].key, *v = entries[i].value;
        if (g_str_equal(key, "monitor")) output = v;
        if (g_str_equal(key, "capacity")) p->capacity = atoi(v);
        if (g_str_equal(key, "mode")) p->windows = g_str_equal(v, "windows");
    }
    p->output = g_strdup(output);
    p->box = g_object_ref_sink(gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 2));
    gtk_widget_set_valign(p->box, GTK_ALIGN_CENTER);
    gtk_container_add(info->get_root_widget(info->obj), p->box);
    gtk_widget_show(p->box);
    p->actions = G_ACTION_GROUP(g_dbus_action_group_get(bus, "org.framework.Desktop",
                                                       "/org/framework/Desktop"));
    g_signal_connect(p->actions, "action-added", G_CALLBACK(draw), p);
    g_signal_connect(p->actions, "action-state-changed", G_CALLBACK(changed), p);
    draw(p->actions, "tasks", p);
    return p;
}

void wbcffi_deinit(void *instance) {
    Panel *p = instance;
    g_signal_handlers_disconnect_by_data(p->actions, p);
    gtk_widget_destroy(p->box);
    g_object_unref(p->box);
    g_object_unref(p->actions);
    g_free(p->output);
    g_free(p);
}
