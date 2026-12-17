#Only the new Firefox may swap with its sole tiled sibling, once per terminal.
set -eu
pair=$(swaymsg -rt get_tree | jq -r --argjson new "$1" '
  .. | objects | select(.layout? == "splith")
  | select([.nodes[]?.app_id] == ["framework-main", "firefox"])
  | select(.nodes[1].id == $new and (.nodes[0].marks | any(startswith("_framework_paired_")) | not))
  | "[con_id=\(.nodes[0].id)] mark --add _framework_paired_\(.nodes[0].id); [con_id=\($new)] swap container with con_id \(.nodes[0].id)"')
if [ -n "$pair" ]; then swaymsg -q "$pair"; fi
