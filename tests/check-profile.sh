#!/usr/bin/env bash
# Called by fresh-install.sh in a disposable directory with an empty environment.
set -e
: "${system:?Run tests/fresh-install.sh instead}"
# shellcheck disable=SC1091
source "$system/etc/set-environment"
set -uo pipefail
export PATH="$system/sw/bin" CARGO_NET_OFFLINE=true
export LOCALE_ARCHIVE="$system/sw/lib/locale/locale-archive"
for tool in framework-settings framework-config framework-window framework-clipboard framework-annotate open \
  restic rclone kanshi upower fwupdmgr nmcli udisksctl discord \
  trash-put trash-list trash-restore imv mpv zathura swappy wf-recorder bluetuith wiremix \
  go gofmt gopls dlv tsc node npm typescript-language-server vscode-html-language-server \
  valgrind strace ltrace direnv atuin git nvim bat macchina codex fzf fd rg wl-copy wl-paste gcc g++ clang clang++ make cmake ctest bear pkg-config \
  clangd clang-format gdb python3 basedpyright basedpyright-langserver ruff nixd nixfmt \
  lua-language-server stylua bash-language-server shellcheck shfmt rustc cargo rustfmt \
  cargo-clippy rust-analyzer rust-gdb kitty zellij yazi lazygit lazydocker btop notify-send \
  sway swaymsg swaylock swayidle awww awww-daemon firefox feishin playerctl wofi mako jq grim slurp wpctl pactl brightnessctl; do
  command -v "$tool" >/dev/null || {
    echo "Missing $tool" >&2
    exit 1
  }
done

export GIT_CONFIG_SYSTEM="$system/etc/gitconfig"
test "$(git config --get core.editor)" = nvim
test "$(git config --get merge.tool)" = nvimdiff
test "$(git config --get init.defaultBranch)" = main
test ! -e "$system/sw/bin/vim" || ! test "$system/sw/bin/vim" -ef "$system/sw/bin/nvim"
test "$(cat "$system/etc/hostname")" = framework
test ! -e "$system/etc/devbook"
test ! -L "$system/etc/devbook"
export XDG_CONFIG_HOME="$system/etc/framework"
jq -e '
  has("hardware-configuration.nix") and has("config/waybar/tasks.c") and
  has("config/bash/interactive.bash") and has("config/sway/bar.sh") and
  has("migrations/rename-links.bash") and has("settings/palettes/interface.json") and
  has("tools/framework-settings/framework_settings/desktop.css") and
  (keys | all(startswith("settings/local/") | not)) and
  (has("settings/preferences.json") | not)
' "$XDG_CONFIG_HOME/update-inputs.json" >/dev/null
export ATUIN_CONFIG_DIR="$system/etc/framework/atuin"
grep -Fxq 'theme = "Framework"' "$XDG_CONFIG_HOME/macchina/macchina.toml"
links=$(grep -o '/nix/store/[^ ]*-framework-links.bash' "$system/etc/profile")
(
  export XDG_CONFIG_HOME="$HOME/custom config"
  mkdir -p "$XDG_CONFIG_HOME"/{kitty,mako,yazi,zellij/layouts,macchina/themes}
  printf 'personal\n' >"$XDG_CONFIG_HOME/kitty/kitty.conf"
  ln -s missing "$XDG_CONFIG_HOME/mako/config"
  ln -s /etc/devbook/other.toml "$XDG_CONFIG_HOME/yazi/theme.toml"
  for item in zellij/config.kdl zellij/layouts/dev.kdl macchina/macchina.toml macchina/themes/Devbook.toml; do
    ln -s "/etc/devbook/$item" "$XDG_CONFIG_HOME/$item"
  done
  for login in first repeat; do
    bash "$links" 2>"$login.log"
    grep -q 'kitty/kitty.conf' "$login.log"
    grep -q 'mako/config' "$login.log"
    test "$(readlink "$HOME/.ideavimrc")" = /etc/framework/ideavimrc
    grep -qx personal "$XDG_CONFIG_HOME/kitty/kitty.conf"
    test "$(readlink "$XDG_CONFIG_HOME/mako/config")" = missing
    test "$(readlink "$XDG_CONFIG_HOME/yazi/theme.toml")" = /etc/devbook/other.toml
    test ! -L "$XDG_CONFIG_HOME/macchina/themes/Devbook.toml"
    for item in zellij/config.kdl zellij/layouts/dev.kdl macchina/macchina.toml macchina/themes/Framework.toml swaylock/config; do
      test "$(readlink "$XDG_CONFIG_HOME/$item")" = "/etc/framework/$item"
      test -s "$system/etc/framework/$item"
    done
  done
)
(
  # A personal config kept its original theme name across a rollback.
  unset XDG_CONFIG_HOME
  mkdir -p "$HOME/rollback/.config/macchina/themes"
  cd "$HOME/rollback/.config/macchina"
  printf 'theme = "Devbook"\n' >macchina.toml
  for name in Devbook Framework; do
    ln -s /etc/devbook/macchina/themes/Devbook.toml "themes/$name.toml"
  done
  HOME="$HOME/rollback" bash "$links" 2>login.log
  grep -Fxq 'theme = "Devbook"' macchina.toml
  for name in Devbook Framework; do
    test "$(readlink "themes/$name.toml")" = /etc/framework/macchina/themes/Framework.toml
  done
)
grep -Fq 'export FRAMEWORK_SWAY_STARTED=1' "$system/etc/profile"
# Exercise the deployed login block with a fake console and compositor.
awk '/case \$- in/ { block = "" }
     { block = block $0 "\n" }
     /^ *esac/ && block ~ /export FRAMEWORK_SWAY_STARTED=1/ { print block; exit }' \
  "$system/etc/profile" >login-block
mkdir console
printf '%s\n' "#!$(command -v bash)" "exit \"\$SWAY_EXIT\"" >console/sway
chmod +x console/sway
login_test() {
  env -i USER=leona HOME="$HOME" CONSOLE="$1" SWAY_EXIT="$2" PATH="$PWD/console" \
    "$(command -v bash)" --noprofile --norc -ilc "tty() { echo \"\$CONSOLE\"; }; source ./login-block; exit 42"
}
for status in 0 1; do
  result=0
  login_test /dev/tty1 "$status" || result=$?
  test "$result" = "$status"
done
result=0
login_test /dev/tty2 0 || result=$?
test "$result" = 42
grep -Fq 'exec sway --config /etc/sway/config' login-block
test ! -e "$system/etc/framework/nvim"
grep -Fxq 'nmap gd <Action>(GotoDeclaration)' "$system/etc/framework/ideavimrc"
echo "Login links and personal overrides OK"
macchina >readouts
grep -q Kernel readouts
mkdir runtime
export XDG_RUNTIME_DIR="$PWD/runtime" ZELLIJ_SESSION_NAME=dev SWAYSOCK="$PWD/runtime/test.sock"
shell() {
  __ETC_PROFILE_DONE=1 LC_ALL=C TERM=xterm-256color bash --noprofile --rcfile "$system/etc/bashrc" -ic "$1"
}
shell 'true' >first
shell 'true' >split.log
rc=$(grep -o '/nix/store/[^ ]*-interactive.bash' "$system/etc/bashrc")
shell "source $rc; declare -p PROMPT_COMMAND" >hooks
test "$(grep -o framework_prompt hooks | wc -l)" -eq 1
grep -q Kernel first
test ! -s split.log
unset ZELLIJ_SESSION_NAME SWAYSOCK XDG_RUNTIME_DIR XDG_CONFIG_HOME
# Evaluate status and PS1 in the interactive child, not in this driver.
# shellcheck disable=SC2016
shell '
  set -e
  mkdir prompt && cd prompt
  framework_prompt
  [[ ${PS1@P} == *"0 "* && ${PS1@P} == *"prompt"* && -z $framework_git ]]
  git init -q
  false || framework_prompt
  [[ ${PS1@P} == *"1 "* && $framework_git == " (main)" ]]
  git -c user.name=Test -c user.email=test@example.invalid commit --allow-empty -qm fixture
  git switch --detach -q
  framework_prompt
  [[ $framework_git == " (HEAD@$(git rev-parse --short HEAD))" ]]
'
echo "Bash prompt, once-per-session greeting and Git defaults OK"

# Check the built generation, even when it hasn't been activated yet.
image=/etc/wallpapers/mars-express.jpg
sway="$system/etc/sway/config"
lock=/etc/framework/swaylock/config
units="$system/etc/systemd/user"
wanted="$units/sway-session.target.wants"
unit="$wanted/wallpaper.service"
test -s "$system$image"
grep -F 'ExecStartPost=' "$unit" | grep -Fq " $(realpath "$system$image")"
test "$(sed -n 's/^ExecStartPost=//p' "$unit")" = "$(sed -n 's/^ExecReload=//p' "$unit")"
grep -Fxq 'exec sh /etc/framework/sway/watch-outputs.sh' "$sway"
test -r "$system/etc/framework/sway/watch-outputs.sh"
grep -Fxq 'exec kitty --class framework-main zellij attach --create dev' "$sway"
grep -Fq 'exec framework-window desktop' "$sway"
grep -Fq '["framework-main", "firefox"]' "$system/etc/framework/sway/place-browser.sh"
grep -Fxq "image=$image" "$system$lock"
grep -Fxq 'no-unlock-indicator' "$system$lock"
grep -Fxq "bindsym \$mod+Escape exec systemctl --user start swaylock.service" "$sway"
grep -Fxq 'Type=forking' "$units/swaylock.service"
grep -Fq "/bin/swaylock --daemonize --config $lock" "$units/swaylock.service"
grep -Fxq 'Restart=always' "$wanted/swayidle.service"
grep -Eq "^ExecStart=.*/swayidle -w timeout 600 '(.*/systemctl --user start swaylock.service)' before-sleep '\1'$" \
  "$wanted/swayidle.service"
echo "Wallpaper and lock configuration OK"

grep -q 'pam_gnome_keyring.so' "$system/etc/pam.d/login"
test "$(grep -Eic '^bindsym .*[$]mod\+m ' "$sway")" -eq 1
grep -Eq '^bindsym .*[$]mod\+m exec .*app_id=.*feishin.* focus.*\|\| feishin --ozone-platform=wayland$' "$sway"
if grep -Eiq '^[[:space:]]*exec(_always)? .*feishin' "$sway"; then
  echo "Feishin must only start on request" >&2
  exit 1
fi
for binding in Play:play-pause Pause:pause Prev:previous Next:next; do
  grep -Fxq "bindsym --no-repeat XF86Audio${binding%:*} exec playerctl --player=Feishin ${binding#*:}" "$sway"
done
echo "Feishin media keys and login keyring configuration OK"

test -s "$system/etc/framework/zellij/config.kdl"
zellij --config "$system/etc/framework/zellij/config.kdl" setup --check >/dev/null

test -r "$RUST_SRC_PATH/std/src/lib.rs"
docker compose version
check_neovim() {
  timeout -k 5 240 nvim --headless "$@" +cquit
  printf '\n'
}
# GDB exits successfully even if "break" could not resolve the source file.
check_breakpoint() {
  "$1" -nx -q -batch -ex "break $2" \
    -ex 'python assert gdb.breakpoints() and gdb.breakpoints()[0].locations' "$3"
}
check_neovim '+luafile editor.lua'
check_neovim '+luafile workspace.lua'
check_neovim '+luafile review.lua'
check_neovim '+luafile launch.lua'
(
  cd go
  export GOTOOLCHAIN=local GOPROXY=off GOTELEMETRY=off
  test -z "$(gofmt -l .)"
  go vet ./...
  go test ./...
  go run . | grep -Fxq 'Hello, Framework'
  check_neovim main_test.go '+luafile ../languages.lua'
)
(cd solid && check_neovim src/index.tsx '+luafile ../languages.lua')
(
  cd rust
  cargo run --frozen
  cargo fmt --check
  cargo clippy --frozen -- -D warnings
  cargo test --frozen
  check_breakpoint rust-gdb src/main.rs:5 target/debug/debug-demo
  check_neovim src/main.rs '+luafile ../projects.lua'
  printf '\nfn unrelated(doubled: i32) -> i32 { doubled }\n' >>src/main.rs
  check_neovim src/main.rs '+luafile ../lsp.lua'
)
(
  cd c
  cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
  cmake --build build
  ./build/c-demo
  ./build/cpp-demo
  check_breakpoint gdb main.c:7 build/c-demo
  check_breakpoint gdb main.cpp:7 build/cpp-demo
  check_neovim main.c '+luafile ../projects.lua'
  check_neovim main.cpp '+luafile ../projects.lua'
  printf '\nint unrelated(int answer) { return answer; }\n' >>main.c
  printf '\nint unrelated(int doubled) { return doubled; }\n' >>main.cpp
  check_neovim main.c '+luafile ../lsp.lua'
  check_neovim main.cpp '+luafile ../lsp.lua'
)
(
  cd python
  python3 main.py
  basedpyright
  ruff check .
  ruff format --check .
  printf '\n\ndef unrelated(doubled: int) -> int:\n    return doubled\n' >>main.py
  check_neovim main.py '+luafile ../lsp.lua'
  check_neovim main.py '+luafile ../debug.lua'
  python3 -m venv --without-pip .venv
)
# Opening a nested project from its parent must still pick up the local venv.
check_neovim python/main.py '+luafile lsp.lua'
check_neovim python/main.py '+luafile debug.lua'
test ! -e "$HOME/.rustup"
echo "Fresh profile checks passed"
