#!/usr/bin/env bash
# Run as a normal user against the installed system or a nixos-rebuild build result.
set -euo pipefail
cd "$(dirname "$0")/.."
system=$(realpath "${1:-/run/current-system}")
repo=$PWD
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{home,c,go,solid/src,python,rust/src}
cp examples/c/{CMakeLists.txt,*.c,*.cpp,*.h,*.hpp} "$tmp/c/"
cp examples/go/{go.mod,*.go} "$tmp/go/"
cp examples/solid/{package.json,package-lock.json,tsconfig.json} "$tmp/solid/"
cp examples/solid/src/*.tsx "$tmp/solid/src/"
cp examples/python/{*.py,pyproject.toml} "$tmp/python/"
cp examples/rust/{Cargo.toml,Cargo.lock} "$tmp/rust/"
cp examples/rust/src/*.rs "$tmp/rust/src/"
cp tests/*.lua "$tmp/"
script=$PWD/tests/check-profile.sh
cd "$tmp"

env -i HOME="$tmp/home" USER="$USER" system="$system" "$system/sw/bin/bash" -e "$script"
if [[ $EUID -ne 0 ]]; then
  env -i HOME="$tmp/home" USER="$USER" TERM=xterm-256color FRAMEWORK_SETTINGS_REPO="$repo" PATH="$system/sw/bin" \
    "$system/sw/bin/timeout" 45 nvim --headless '+lua vim.cmd.luafile(vim.env.FRAMEWORK_SETTINGS_REPO .. "/tests/settings/editor.lua")' +cquit
fi
