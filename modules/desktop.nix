{ pkgs, ... }:
{
  services.desktopManager.plasma6.enable = true;
  services.displayManager.plasma-login-manager.enable = true;
  programs.kde-pim.enable = false;
  environment.plasma6.excludePackages = with pkgs.kdePackages; [
    discover
    elisa
    kate
    krdp
  ];

  services.pipewire = {
    enable = true;
    alsa.enable = true;
    pulse.enable = true;
  };
  security.rtkit.enable = true;
  nixpkgs.config.allowUnfreePackages = [ "discord" "discord-unwrapped" ];
  programs.firefox.enable = true;
  environment.systemPackages = [ pkgs.discord ];
}
