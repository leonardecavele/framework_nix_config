{
  prefs,
  generated,
  pkgs,
  lib,
  ...
}:
{
  environment =
    let
      paper = prefs."appearance.paper";
      palette =
        if
          lib.elem paper [
            "white"
            "latte"
          ]
        then
          "mars-express"
        else
          paper;
      c = builtins.fromJSON (builtins.readFile (../settings/palettes + "/${palette}.json"));
    in
    {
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
        FZF_DEFAULT_OPTS = "--color=light,fg:${c.text},bg:-1,fg+:${c.text},bg+:${c.selection},hl:${c.clay},hl+:${c.clay},info:${c.textMuted},pointer:${c.accent},prompt:${c.accent},marker:${c.accent},border:${c.line}";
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
