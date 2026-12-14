#!/usr/bin/env bash
# Run as a normal user against the installed system or a nixos-rebuild build result.
set -euo pipefail
cd "$(dirname "$0")/.."
system=$(realpath "${1:-/run/current-system}")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{home,c,python,rust/src}
cp examples/c/{CMakeLists.txt,*.c,*.cpp,*.h,*.hpp} "$tmp/c/"
cp examples/python/{*.py,pyproject.toml} "$tmp/python/"
cp examples/rust/{Cargo.toml,Cargo.lock} "$tmp/rust/"
cp examples/rust/src/*.rs "$tmp/rust/src/"
cp tests/*.lua "$tmp/"
cd "$tmp"

env -i HOME="$tmp/home" USER="$USER" system="$system" "$system/sw/bin/bash" -e <<'CHECKS'
# shellcheck disable=SC1091
source "$system/etc/set-environment"
set -uo pipefail
export PATH="$system/sw/bin" CARGO_NET_OFFLINE=true
export LOCALE_ARCHIVE="$system/sw/lib/locale/locale-archive"
for tool in git nvim bat macchina codex fzf fd rg wl-copy wl-paste gcc g++ clang clang++ make cmake ctest bear pkg-config \
  clangd clang-format gdb python3 basedpyright basedpyright-langserver ruff nixd nixfmt \
  lua-language-server stylua bash-language-server shellcheck shfmt rustc cargo rustfmt \
  cargo-clippy rust-analyzer rust-gdb kitty zellij yazi lazygit lazydocker btop notify-send \
  sway swaymsg swaylock swayidle awww awww-daemon firefox feishin playerctl wofi mako jq grim slurp wpctl brightnessctl; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done

export GIT_CONFIG_SYSTEM="$system/etc/gitconfig"
test "$(git config --get core.editor)" = nvim
test "$(git config --get merge.tool)" = nvimdiff
test "$(git config --get init.defaultBranch)" = main
test ! -e "$system/sw/bin/vim" || ! test "$system/sw/bin/vim" -ef "$system/sw/bin/nvim"
export XDG_CONFIG_HOME="$system/etc/devbook"
links=$(grep -o '/nix/store/[^ ]*-devbook-links.bash' "$system/etc/profile")
(
  export XDG_CONFIG_HOME="$HOME/custom config"
  mkdir -p "$XDG_CONFIG_HOME"/{kitty,mako}
  printf 'personal\n' > "$XDG_CONFIG_HOME/kitty/kitty.conf"
  ln -s missing "$XDG_CONFIG_HOME/mako/config"
  for login in first repeat; do
    bash "$links" 2> "$login.log"
    grep -q 'kitty/kitty.conf' "$login.log"
    grep -q 'mako/config' "$login.log"
    grep -qx personal "$XDG_CONFIG_HOME/kitty/kitty.conf"
    test "$(readlink "$XDG_CONFIG_HOME/mako/config")" = missing
    test "$(readlink "$XDG_CONFIG_HOME/zellij/config.kdl")" = /etc/devbook/zellij/config.kdl
  done
)
grep -Fq 'sway --config /etc/sway/config' "$system/etc/profile"
test ! -e "$system/etc/devbook/nvim"
echo "Login links and personal overrides OK"
macchina > readouts
grep -q Kernel readouts
mkdir runtime
export XDG_RUNTIME_DIR="$PWD/runtime" ZELLIJ_SESSION_NAME=dev SWAYSOCK="$PWD/runtime/test.sock"
shell() {
  __ETC_PROFILE_DONE=1 LC_ALL=C TERM=xterm-256color bash --noprofile --rcfile "$system/etc/bashrc" -ic "$1"
}
shell 'true' > first
shell 'true' > split
rc=$(grep -o '/nix/store/[^ ]*-interactive.bash' "$system/etc/bashrc")
shell "source $rc; declare -p PROMPT_COMMAND" > hooks
test "$(grep -o devbook_prompt hooks | wc -l)" -eq 1
grep -q Kernel first
test ! -s split
unset ZELLIJ_SESSION_NAME SWAYSOCK XDG_RUNTIME_DIR XDG_CONFIG_HOME
shell '
  set -e
  mkdir prompt && cd prompt
  devbook_prompt
  [[ ${PS1@P} == *"0 "* && ${PS1@P} == *"prompt"* && -z $devbook_git ]]
  git init -q
  false || devbook_prompt
  [[ ${PS1@P} == *"1 "* && $devbook_git == " (main)" ]]
  git -c user.name=Test -c user.email=test@example.invalid commit --allow-empty -qm fixture
  git switch --detach -q
  devbook_prompt
  [[ $devbook_git == " (HEAD@$(git rev-parse --short HEAD))" ]]
'
echo "Bash prompt, once-per-session greeting and Git defaults OK"

# Check the built generation, even when it hasn't been activated yet.
image=/etc/wallpapers/mars-express.jpg
sway="$system/etc/sway/config"
lock=/etc/devbook/swaylock/config
units="$system/etc/systemd/user"
wanted="$units/sway-session.target.wants"
unit="$wanted/wallpaper.service"
test -s "$system$image"
grep -F 'ExecStartPost=' "$unit" | grep -Fq " $(realpath "$system$image")"
test "$(sed -n 's/^ExecStartPost=//p' "$unit")" = "$(sed -n 's/^ExecReload=//p' "$unit")"
grep -Fxq 'exec sh /etc/devbook/sway/watch-outputs.sh' "$sway"
test -r "$system/etc/devbook/sway/watch-outputs.sh"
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
test "$(grep -Eic '^bindsym .*\$mod\+m ' "$sway")" -eq 1
grep -Eq '^bindsym .*\$mod\+m exec .*app_id=.*feishin.* focus.*\|\| feishin --ozone-platform=wayland$' "$sway"
if grep -Eiq '^[[:space:]]*exec(_always)? .*feishin' "$sway"; then
  echo "Feishin must only start on request" >&2
  exit 1
fi
for binding in Play:play-pause Pause:pause Prev:previous Next:next; do
  grep -Fxq "bindsym --no-repeat XF86Audio${binding%:*} exec playerctl --player=Feishin ${binding#*:}" "$sway"
done
echo "Feishin media keys and login keyring configuration OK"

test -s "$system/etc/devbook/zellij/config.kdl"
zellij --config "$system/etc/devbook/zellij/config.kdl" setup --check >/dev/null

test -r "$RUST_SRC_PATH/std/src/lib.rs"
docker compose version
check_neovim() {
  timeout 240 nvim --headless "$@" +cquit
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
CHECKS
