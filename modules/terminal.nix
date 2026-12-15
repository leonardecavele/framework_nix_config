{
  prefs,
  generated,
  pkgs,
  lib,
  ...
}:
{
  environment = {
    systemPackages =
      with pkgs;
      [
        kitty
        zellij
        yazi
        lazygit
        fzf
        fd
        ripgrep
        bat
        macchina
        trash-cli
      ]
      ++ lib.optional prefs."terminal.atuin" atuin
      ++ lib.optional prefs."applications.btop" btop
      ++ lib.optional prefs."development.docker" lazydocker;
    sessionVariables = {
      # Kitty is the desktop terminal. Keep Zellij from offering to replace it.
      ATUIN_CONFIG_DIR = "/etc/framework/atuin";
      ZELLIJ_DESKTOP_INTEGRATION = "off";
      FZF_DEFAULT_OPTS = "--color=light";
      FZF_DEFAULT_COMMAND = "fd --type f --hidden --exclude .git";
    };
    etc."framework/atuin/config.toml".text = ''
      auto_sync = false
      update_check = false
      bind_ctrl_r = false
      bind_up_arrow = false
      bind_ai_resume = false
      secrets_filter = true
      history_filter = ["^ ", "(?i)(password|passwd|secret|token|api[_-]?key|authorization)[ =:]"]
    '';
  };
  programs = {
    ssh.startAgent = true;
    direnv = {
      enable = true;
      nix-direnv.enable = true;
    };
    bash = {
      completion.enable = true;
      promptInit = lib.mkForce "";
      interactiveShellInit = ''
        source ${pkgs.replaceVars "${generated}/bash/interactive.bash" { inherit (pkgs) git fzf; }}
      '';
    };
  };
}
