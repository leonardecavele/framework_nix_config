#!/usr/bin/env bash
# Uses the same Nix modules as the system. Does not require hardware-configuration.nix.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/settings"
cp -r config modules tools "$tmp/"
cp -r settings/palettes "$tmp/settings/"
cp settings/{schema,themes}.json "$tmp/settings/"
prefs="$tmp/settings/preferences.json"
cat >"$prefs" <<'JSON'
{
  "version": 1,
  "values": {
    "appearance.motion": false,
    "terminal.opacity": 0.75,
    "desktop.gaps": 8,
    "general.keyboard": "fr",
    "bootloader.theme": "standard",
    "appearance.lock": "solid",
    "applications.feishin": false,
    "keybindings.sway.browser": ["Super+o", "Super+Shift+o"],
    "terminal.atuin": false,
    "keybindings.bash.history": ["Alt+r"],
    "keybindings.kitty.paste": ["Ctrl+Shift+p"],
    "keybindings.zellij.unlock": ["Ctrl+b"],
    "keybindings.neovim.rename": ["<leader>re"]
  }
}
JSON
build() {
  nix-build --no-out-link --argstr root "$tmp" -E '
    { root }:
    let pkgs = import <nixpkgs> {};
        module = import (root + "/modules/settings.nix") { inherit pkgs; inherit (pkgs) lib; };
        args = module._module.args;
    in assert args.prefs."bootloader.theme" != "standard" || args.grubTheme == null;
       [ args.generated ] ++ module.system.checks' | sed -n '1p'
}
out=$(build)
# The GTK check must still build, but UI-only edits must reuse generated files.
printf '\n# UI-only change\n' >>"$tmp/tools/framework-settings/framework_settings/gtk_projects.py"
test "$(build)" = "$out"
grep -Fxq "bindsym --no-repeat \$mod+Shift+d exec framework-window more" "$out/sway/config"
grep -Fq '"motion": "off"' "$out/waybar/config.json"
grep -Fq '"cffi/clock"' "$out/waybar/config.json"
grep -Fq 'background-color 0ms' "$out/waybar/style.css"
grep -Fxq 'gaps inner 8' "$out/sway/config"
grep -q 'xkb_layout fr' "$out/sway/config"
grep -Fxq "bindsym \$mod+Shift+o exec firefox" "$out/sway/config"
grep -Fxq "bindsym \$mod+o exec firefox" "$out/sway/config"
if grep -qi feishin "$out/sway/config"; then exit 1; fi
grep -Fxq 'map ctrl+shift+p paste_from_clipboard' "$out/kitty/kitty.conf"
grep -Fq 'transparent_background_colors #F5F5F5@0.75' "$out/kitty/kitty.conf"
grep -Fq '"\er": __fzf_history__' "$out/bash/interactive.bash"
grep -Fq 'bind "Ctrl b"' "$out/zellij/config.kdl"
grep -Fq 'no-unlock-indicator' "$out/swaylock/config"
grep -Fxq 'color=25282a' "$out/swaylock/config"
grep -Fq '"keybindings.neovim.rename": ["<leader>re"]' "$out/settings.json"
if command -v zellij >/dev/null; then
  zellij --config "$out/zellij/config.kdl" setup --check >/dev/null
fi
printf '%s\n' '{"version":1,"values":{"desktop.lock":false}}' >"$prefs"
if build >"$tmp/bad" 2>&1 || ! grep -q 'Invalid settings: desktop.lock' "$tmp/bad"; then
  cat "$tmp/bad" >&2
  exit 1
fi
printf '%s\n' '{"version":1,"values":{"keybindings.sway.browser":["Super+m"]}}' >"$prefs"
if build >"$tmp/bad" 2>&1 || ! grep -q 'also used by' "$tmp/bad"; then
  cat "$tmp/bad" >&2
  exit 1
fi
mv "$prefs" "$tmp/overrides.json"
ln -s "$tmp/overrides.json" "$prefs"
if build >"$tmp/bad" 2>&1 || ! grep -q 'Expected a regular settings file: preferences.json' "$tmp/bad"; then
  cat "$tmp/bad" >&2
  exit 1
fi
echo 'Generated preference and validation checks passed'
