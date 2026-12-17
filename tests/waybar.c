/* Exercise the same static callbacks as Waybar without exporting a test ABI. */
#include "tasks.c"

static int calls;
static const char *expected;

static void activated(GSimpleAction *action, GVariant *arg, gpointer data) {
    const char *name, *key, *output;
    int x;
    g_variant_get(arg, "(&s&s&si)", &name, &key, &output, &x);
    g_assert_cmpstr(name, ==, expected);
    g_assert_cmpstr(key, ==, "browser");
    g_assert_cmpstr(output, ==, "DP-1");
    calls++;
}

static void refresh(Panel *p, gboolean reverse, const char *badge) {
    GVariantBuilder b;
    g_variant_builder_init(&b, G_VARIANT_TYPE("a(sssss)"));
    for (int i = 0; i < 2; ++i) {
        if (reverse == i)
            g_variant_builder_add(&b, "(sssss)", "browser", "Browser", "folder",
                                  reverse ? "active" : "open", badge);
        else
            g_variant_builder_add(&b, "(sssss)", "editor", "Editor", "folder", "closed", "");
    }
    g_autoptr(GVariant) value = g_variant_ref_sink(g_variant_builder_end(&b));
    sync_tasks(p, value);
}

static void pump(void) {
    gint64 deadline = g_get_monotonic_time() + 550000;
    while (g_get_monotonic_time() < deadline) {
        while (g_main_context_iteration(NULL, FALSE)) {}
        g_usleep(1000);
    }
}

int main(int argc, char **argv) {
    gtk_init(&argc, &argv);
    GtkWidget *win = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    Panel *p = g_new0(Panel, 1);
    p->output = g_strdup("DP-1");
    p->capacity = 5;
    p->animate = TRUE;
    p->channel = "tasks";
    p->buttons = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, destroy);
    p->box = g_object_ref_sink(gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0));
    gtk_container_add(GTK_CONTAINER(win), p->box);
    p->actions = G_ACTION_GROUP(g_simple_action_group_new());
    g_autoptr(GSimpleAction) bar = g_simple_action_new("bar", G_VARIANT_TYPE("(sssi)"));
    g_signal_connect(bar, "activate", G_CALLBACK(activated), NULL);
    g_action_map_add_action(G_ACTION_MAP(p->actions), G_ACTION(bar));
    refresh(p, FALSE, "");
    Task *t = g_hash_table_lookup(p->buttons, "browser");
    GtkWidget *w = t->button;
    GdkPixbuf *pixbuf = t->pixbuf;
    g_assert_nonnull(pixbuf);
    gtk_widget_set_size_request(w, 44, 44);
    gtk_widget_show_all(win);
    gtk_widget_grab_focus(w);
    pump();
    GdkEventButton click = { .type = GDK_BUTTON_PRESS, .button = 1, .x = 5, .y = 5 };
    GdkEventCrossing enter = { .type = GDK_ENTER_NOTIFY };
    expected = "hover";
    crossing(w, &enter, t);
    press(w, &click, t);
    guint tick_id = t->tick;
    g_assert_cmpuint(tick_id, !=, 0);
    refresh(p, TRUE, "9+");
    g_assert_true(g_hash_table_lookup(p->buttons, "browser") == t);
    g_assert_true(t->button == w && t->pixbuf == pixbuf && t->tick == tick_id);
    g_assert_true(gtk_window_get_focus(GTK_WINDOW(win)) == w && t->hovering && t->pressed);
    g_assert_cmpstr(gtk_label_get_text(GTK_LABEL(t->badge)), ==, "9+");
    int position;
    gtk_container_child_get(GTK_CONTAINER(p->box), w, "position", &position, NULL);
    g_assert_cmpint(position, ==, 3);
    expected = "open";
    release(w, &click, t);
    release(w, &click, t);
    g_assert_cmpint(calls, ==, 2);
    pump();
    g_assert_true(!t->tick && t->line == 19 && t->scale == 1);
    press(w, &click, t);
    enter.type = GDK_LEAVE_NOTIFY;
    expected = "leave";
    crossing(w, &enter, t);
    release(w, &click, t);
    g_assert_cmpint(calls, ==, 3);
    press(w, &click, t);
    cancel(w, NULL, t);
    release(w, &click, t);
    g_assert_cmpint(calls, ==, 3);
    expected = "context";
    click.button = 3;
    press(w, &click, t);
    release(w, &click, t);
    g_assert_cmpint(calls, ==, 4);
    expected = "choose";
    GdkEventKey up = { .keyval = GDK_KEY_Up };
    keyboard(w, &up, t);
    g_assert_cmpint(calls, ==, 5);
    pump();
    p->animate = FALSE;
    refresh(p, FALSE, "");
    g_assert_true(!t->tick && t->line == 7 && !gtk_widget_get_visible(t->badge));
    queue(p->actions, "tasks", p);
    guint frame = p->frame;
    for (int i = 0; i < 20; ++i) queue(p->actions, "tasks", p);
    g_assert_true(frame && frame == p->frame);
    wbcffi_deinit(p);
    gtk_widget_destroy(win);
    pump();
    g_print("Waybar identity, reorder, badge, press, cancellation, keyboard and teardown OK\n");
    return 0;
}
