{
  generated,
  lib,
  pkgs,
  ...
}:
let
  # Only deploy the native files these applications look up under XDG_CONFIG_HOME.
  files = [
    "kitty/kitty.conf"
    "zellij/config.kdl"
    "zellij/layouts/dev.kdl"
    "macchina/macchina.toml"
    "macchina/themes/Framework.toml"
    "swaylock/config"
    "wofi/style.css"
    "mako/config"
    "btop/btop.conf"
    "lazygit/config.yml"
    "yazi/theme.toml"
  ];
  links = pkgs.writeText "framework-links.bash" ''
    ${pkgs.bash}/bin/bash ${../migrations/rename-links.bash}
    for item in ${lib.escapeShellArgs files}; do
      dest="''${XDG_CONFIG_HOME:-$HOME/.config}/$item"
      target="/etc/framework/$item"
      if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
        mkdir -p "$(dirname "$dest")" && ln -sT "$target" "$dest"
      elif [ "$(readlink "$dest")" != "$target" ]; then
        printf 'Keeping personal configuration at %s instead of %s\n' "$dest" "$target" >&2
      fi
    done
    unset dest target item
  '';
in
{
  environment.etc = lib.listToAttrs (
    map (file: {
      name = "framework/${file}";
      value.source =
        if
          builtins.elem file [
            "kitty/kitty.conf"
            "zellij/config.kdl"
            "swaylock/config"
            "mako/config"
          ]
        then
          "${generated}/${file}"
        else
          ../config + "/${file}";
    }) files
  );

  programs.bash.loginShellInit = lib.mkBefore ''
    if [ "$USER" = leona ]; then
      source ${links}
    fi
  '';
}
