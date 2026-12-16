#Build once at session start and on output changes. No polling.
set -eu
file="$XDG_RUNTIME_DIR/framework-waybar.json"
swaymsg -rt get_outputs | jq -e --slurpfile bar /etc/framework/waybar/config.json '
  [.[] | select(.active) | .rect.width as $width | .name as $output |
    $bar[0] | .output = $output |
    if ($output | test("^[A-Za-z0-9._-]+$")) then
      (.network, .pulseaudio, .battery, .clock)."on-click" |= ("swaymsg -q focus output " + $output + " && " + .)
    else . end |
    if $width < 700 then .["modules-center"] = [] | .["modules-right"] = ["pulseaudio", "clock"]
    elif $width < 980 then .["modules-center"] = ["sway/window#projects", "sway/window#settings", "sway/window#config"] | .["fixed-center"] = false
    else . end] | select(length > 0)' >"$file.tmp"
mv "$file.tmp" "$file"
