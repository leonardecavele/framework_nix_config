{
  prefs,
  generated,
  pkgs,
  lib,
  ...
}:
{
  environment.systemPackages =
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
    ]
    ++ lib.optional prefs."applications.btop" btop
    ++ lib.optional prefs."development.docker" lazydocker;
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
      source ${pkgs.replaceVars "${generated}/bash/interactive.bash" { inherit (pkgs) git fzf; }}
    '';
  };
}
