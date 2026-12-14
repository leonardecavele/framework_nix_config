{
  imports = [
    ./hardware-configuration.nix
    ./modules/boot.nix
    ./modules/desktop.nix
    ./modules/session.nix
    ./modules/config-files.nix
    ./modules/terminal.nix
    ./modules/editor.nix
    ./modules/development.nix
    ./modules/maintenance.nix
  ];

  networking = {
    hostName = "framework";
    networkmanager.enable = true;
    firewall.enable = true;
  };

  time.timeZone = "Europe/Paris";
  i18n.defaultLocale = "en_US.UTF-8";
  services.xserver.xkb.layout = "us";
  console.keyMap = "us";

  users.users.leona = {
    isNormalUser = true;
    extraGroups = [
      "wheel"
      "networkmanager"
    ];
  };

  system.stateVersion = "26.11";
}
