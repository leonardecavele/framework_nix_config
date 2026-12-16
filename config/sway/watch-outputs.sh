# A newly connected screen has no awww image. Sway closes this stream on logout.
swaymsg -mrt subscribe '["output"]' | while read -r _; do
  systemctl --user reload wallpaper.service
  @if:appearance.bar@ systemctl --user reload framework-waybar.service
  swaymsg -q '[app_id="^framework-floating$"] resize set width @terminal.floatWidth@ ppt height @terminal.floatHeight@ ppt, move position center' || true
done
