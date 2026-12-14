#!/usr/bin/env bash
# Only handle absolute symlinks made by the pre-rename login script.
set -eu
config=${XDG_CONFIG_HOME:-$HOME/.config}
from=/etc/devbook
to=/etc/framework
old_theme=macchina/themes/Devbook.toml
new_theme=macchina/themes/Framework.toml

if [[ $# == 1 && $1 == --rollback ]]; then
  if [[ ! -f $from/$old_theme || -e $to/$new_theme ]]; then
    echo "Boot the previous generation before restoring its links." >&2
    exit 1
  fi
  from=/etc/framework
  to=/etc/devbook
  old_theme=macchina/themes/Framework.toml
  new_theme=macchina/themes/Devbook.toml
elif (($#)); then
  echo "Usage: bash $0 [--rollback]" >&2
  exit 1
fi

managed() {
  [[ -L $config/$1 && $(readlink -- "$config/$1") == "$2" ]]
}

# This list describes the old generation. Do not extend it for new applications.
failed=0
for item in kitty/kitty.conf zellij/config.kdl zellij/layouts/dev.kdl macchina/macchina.toml \
  swaylock/config wofi/style.css mako/config btop/btop.conf lazygit/config.yml yazi/theme.toml; do
  if managed "$item" "$from/$item"; then
    ln -sfnT -- "$to/$item" "$config/$item" || failed=1
  fi
done

# A previous migration may have kept this alias for a personal Macchina config.
if managed "$new_theme" "$from/$old_theme"; then
  ln -sfnT -- "$to/$new_theme" "$config/$new_theme"
fi

# Macchina also changed the filename. Retire only a known managed link.
if managed "$old_theme" "$from/$old_theme"; then
  if [[ ! -e $config/$new_theme && ! -L $config/$new_theme ]]; then
    ln -sT -- "$to/$new_theme" "$config/$new_theme"
  fi
  if managed macchina/macchina.toml "$to/macchina/macchina.toml" ||
    [[ ! -e $config/macchina/macchina.toml && ! -L $config/macchina/macchina.toml ]]; then
    unlink -- "$config/$old_theme"
  else
    ln -sfnT -- "$to/$new_theme" "$config/$old_theme"
  fi
fi
exit "$failed"
