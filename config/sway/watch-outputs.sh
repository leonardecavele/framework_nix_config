# A newly connected screen has no awww image. Sway closes this stream on logout.
swaymsg -mrt subscribe '["output"]' | while read -r _; do
  systemctl --user reload wallpaper.service
done
