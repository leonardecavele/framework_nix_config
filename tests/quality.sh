#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ${1-} != --inside ]]; then
  channel=$(<nixpkgs-channel)
  version=$(nix-instantiate --eval -E '(import <nixpkgs> {}).lib.version')
  if [[ $version != "\"${channel##*/nixos-}\"" ]]; then
    echo "Expected $channel, found $version. Check NIX_PATH." >&2
    exit 1
  fi
  exec nix-shell --pure -p gitMinimal ruff basedpyright \
    'python3.withPackages (ps: [ ps.textual ps.pillow ps.secretstorage ])' nixfmt statix deadnix shellcheck shfmt luajitPackages.luacheck stylua \
    --run 'bash tests/quality.sh --inside'
fi

git rev-parse --show-toplevel >/dev/null
if git grep -ni devbook -- configuration.nix modules config examples ||
  git ls-files modules config examples | grep -i devbook; then
  echo "Keep the old name out of active configuration and paths." >&2
  exit 1
fi
mapfile -d '' -t nix_files < <(git ls-files -z '*.nix')
bash_files=(tests/*.sh config/bash/*.bash migrations/*.bash)
sh_files=(config/sway/*.sh)

for file in "${nix_files[@]}"; do statix check "$file"; done
deadnix --fail "${nix_files[@]}"
shellcheck -s bash "${bash_files[@]}"
shellcheck -s sh "${sh_files[@]}"
luacheck config/nvim tests --std luajit --globals vim
nixfmt --check "${nix_files[@]}"
shfmt -d -i 2 -ci "${bash_files[@]}" "${sh_files[@]}"
stylua --check --indent-type Spaces --indent-width 2 --column-width 110 config/nvim tests
ruff check tools tests/settings tests/desktop-panels.py tests/grub-resources.py
ruff format --check tools tests/settings tests/desktop-panels.py tests/grub-resources.py
(cd tools/framework-settings && basedpyright --pythonpath "$(command -v python3)" --level error .)
git diff --check
echo "Quality checks passed"
