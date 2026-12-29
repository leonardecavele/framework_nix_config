"""Run in an isolated Sway test session with no Framework panels open."""

import json
import select
import subprocess
import time

from gi.repository import Gio, GLib


def panels(node):
    if node.get("app_id") == "framework-panel":
        yield node["id"]
    for child in node["nodes"] + node["floating_nodes"]:
        yield from panels(child)


def exercise(stream, app):
    # Sway sends the initial tick after installing the subscription. Without
    # this barrier a fast first window can open before we start observing it.
    deadline = time.monotonic() + 10
    while select.select([stream], [], [], max(0, deadline - time.monotonic()))[0]:
        if json.loads(stream.readline()).get("first") is True:
            break
    else:
        raise TimeoutError("Sway did not acknowledge the event subscription")

    visible = set(
        panels(json.loads(subprocess.check_output(["swaymsg", "-rt", "get_tree"])))
    )
    if visible:
        raise SystemExit("Close Framework panels before starting this test.")

    def show(requests, expected):
        for command in requests.split():
            app.activate_action("show", GLib.Variant("as", [command]))
        app.get_dbus_connection().flush_sync(None)
        deadline = time.monotonic() + 60
        while select.select([stream], [], [], max(0, deadline - time.monotonic()))[0]:
            event = json.loads(stream.readline())
            window = event.get("container", {})
            if window.get("app_id") != "framework-panel":
                continue
            change, identifier = event["change"], window["id"]
            if change == "new":
                if visible:
                    raise AssertionError(
                        "A new panel opened before its predecessor closed"
                    )
                visible.add(identifier)
            elif change == "close":
                visible.remove(identifier)
                if expected is None:
                    return
            elif change == "focus" and identifier in visible:
                if window.get("name") != expected:
                    raise AssertionError("Unexpected intermediate panel received focus")
                return
        raise TimeoutError(f"Missing panel event for {expected!r}")

    show("settings", "Framework Settings")
    show(
        " ".join(
            ["menu quick projects search settings menu projects settings quick search"]
            * 2
        ),
        "Framework",
    )
    show("search", None)
    if visible:
        raise AssertionError("The launcher did not toggle off")
    print("Sway panel replacement, twenty requests and final toggle passed")


if __name__ == "__main__":
    app = Gio.Application(application_id="org.framework.Desktop")
    app.register(None)
    if not app.get_is_remote():
        raise SystemExit(
            "Start the Framework desktop in an isolated Sway session first."
        )
    with subprocess.Popen(
        ["swaymsg", "-mrt", "subscribe", '["window","tick"]'],
        stdout=subprocess.PIPE,
        bufsize=0,
    ) as watcher:
        try:
            exercise(watcher.stdout, app)
        finally:
            watcher.terminate()
