#Build once at session start and on output changes. No polling.
set -eu
file="$XDG_RUNTIME_DIR/framework-waybar.json"
swaymsg -rt get_outputs | jq -e --slurpfile bar /etc/framework/waybar/config.json '
  [.[] | select(.active) | .rect.width as $width | .name as $output |
    $bar[0] | .output = $output |
    if ($output | test("^[A-Za-z0-9._-]+$")) then
      (.network, .pulseaudio, .battery, .clock, .["custom/start"], .["custom/search"], .["custom/settings"])."on-click" |= ("swaymsg -q focus output " + $output + " && " + .)
    else . end |
    (.["cffi/tasks"], .["cffi/windows"]).monitor = $output |
    (if $width < 700 then
      .["custom/search"].format = " " | .name = "compact" |
      .["modules-right"] = ["pulseaudio", "clock", "custom/settings"] |
      .["fixed-center"] = false
    elif $width < 980 then .name = "small" | .["fixed-center"] = false
    else .name = "wide" end) |
    .["cffi/tasks"].capacity = ([0, (($width - (if $width < 700 then 465 elif $width < 980 then 628 else 820 end)) / 48 | floor)] | max)
  ] | select(length > 0)' >"$file.tmp"
mv "$file.tmp" "$file"
