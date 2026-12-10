{ pkgs, ... }:
{
  imports = [
    ./hardware-configuration.nix
    ./modules/boot.nix
    ./modules/desktop.nix
    ./modules/development.nix
    ./modules/maintenance.nix
  ];

  networking.hostName = "devbook";
  networking.networkmanager.enable = true;
  networking.firewall.enable = true;

  time.timeZone = "Europe/Paris";
  i18n.defaultLocale = "en_US.UTF-8";
  services.xserver.xkb.layout = "fr";
  console.useXkbConfig = true;

  users.users.leona = {
    isNormalUser = true;
    extraGroups = [ "wheel" "networkmanager" ];
  };

  environment.systemPackages = [ pkgs.git pkgs.vim ];
  environment.variables.EDITOR = "vim";
  nixpkgs.config.allowUnfree = true;

  system.stateVersion = "26.11";
}
