{ pkgs, lib, ... }:
{
  environment.systemPackages = with pkgs; [
    kitty zellij yazi lazygit lazydocker btop fzf fd ripgrep bat macchina
  ];
  environment.sessionVariables = {
    # Kitty is the desktop terminal. Keep Zellij from offering to replace it.
    ZELLIJ_DESKTOP_INTEGRATION = "off";
    FZF_DEFAULT_OPTS = "--color=light";
    FZF_DEFAULT_COMMAND = "fd --type f --hidden --exclude .git";
  };
  programs.bash = {
    completion.enable = true;
    promptInit = lib.mkForce "";
    interactiveShellInit = ''
      source ${pkgs.replaceVars ../config/bash/interactive.bash { inherit (pkgs) git fzf; }}
    '';
  };
  environment.etc."devbook".source = ../config;
  programs.bash.loginShellInit = lib.mkBefore ''
    if [ "$USER" = leona ]; then
      for item in kitty/kitty.conf zellij/config.kdl zellij/layouts/dev.kdl \
        macchina/macchina.toml macchina/themes/Devbook.toml \
        swaylock/config wofi/style.css mako/config btop/btop.conf lazygit/config.yml yazi/theme.toml; do
        dest="''${XDG_CONFIG_HOME:-$HOME/.config}/$item"
        if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
          mkdir -p "$(dirname "$dest")" && ln -sT "/etc/devbook/$item" "$dest"
        fi
      done
      unset dest item
    fi
  '';
}
