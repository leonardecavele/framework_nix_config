{ prefs, ... }:
{
  imports = [
    ./modules/settings.nix
    ./hardware-configuration.nix
    ./modules/boot.nix
    ./modules/desktop.nix
    ./modules/session.nix
    ./modules/hardware.nix
    ./modules/media.nix
    ./modules/config-files.nix
    ./modules/terminal.nix
    ./modules/editor.nix
    ./modules/editors.nix
    ./modules/development.nix
    ./modules/backup.nix
    ./modules/maintenance.nix
  ];

  networking = {
    hostName = prefs."general.hostname";
    networkmanager.enable = true;
    firewall.enable = true;
  };

  time.timeZone = prefs."general.timezone";
  i18n.defaultLocale = prefs."general.language";
  services.xserver.xkb.layout = prefs."general.keyboard";
  console.keyMap =
    {
      us = "us";
      fr = "fr";
      gb = "uk";
      de = "de";
    }
    .${prefs."general.keyboard"};

  users.users.leona = {
    isNormalUser = true;
    extraGroups = [
      "wheel"
      "networkmanager"
    ];
  };

  system.stateVersion = "26.11";
}
