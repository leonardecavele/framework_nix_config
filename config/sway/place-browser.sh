# Only swap the original terminal and Firefox when they are horizontal siblings.
swaymsg -r -t get_tree | jq -r '
  .. | objects | select(.layout? == "splith")
  | select([.nodes[]?.app_id] == ["framework-main", "firefox"])
  | "[con_id=\(.nodes[1].id)] swap container with con_id \(.nodes[0].id)"
' | while IFS= read -r command; do
  swaymsg "$command"
done
