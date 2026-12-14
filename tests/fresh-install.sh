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
script=$PWD/tests/check-profile.sh
cd "$tmp"

env -i HOME="$tmp/home" USER="$USER" system="$system" "$system/sw/bin/bash" -e "$script"
