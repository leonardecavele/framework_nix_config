#Build once at session start and on output changes. No polling.
set -eu
file="$XDG_RUNTIME_DIR/framework-waybar.json"
swaymsg -rt get_outputs | jq -e --slurpfile bar /etc/framework/waybar/config.json '
  [.[] | select(.active) | .rect.width as $width | .name as $output |
    $bar[0] | .output = $output |
    if ($output | test("^[A-Za-z0-9._-]+$")) then
      (.network, .pulseaudio, .battery)."on-click" |= ("swaymsg -q focus output " + $output + " && " + .)
    else . end |
    (.["cffi/tasks"], .["cffi/windows"], .["cffi/clock"]).monitor = $output |
    (if $width < 790 then
      .name = "compact" | .["fixed-center"] = false |
      .["modules-right"] = ["pulseaudio", "cffi/clock"]
    elif $width < 1100 then .name = "small"
    else .name = "wide" end) |
    #Reserve the outside groups and one slot for overflow.
    .["cffi/tasks"].capacity = ([0, (($width - (if $width < 790 then 502 elif $width < 1100 then 762 elif $width < 1340 then 914 else 984 end)) / 44 | floor)] | max)
  ] | select(length > 0)' >"$file.tmp"
mv "$file.tmp" "$file"
