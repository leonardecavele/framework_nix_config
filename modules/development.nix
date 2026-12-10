{ lib, pkgs, ... }:
{
  environment.systemPackages = with pkgs; [
    gcc
    (lib.lowPrio clang)
    gdb
    gnumake
    cmake
    pkg-config
    python3
    rustup
    pycharm
    intellij-idea
    rust-rover
    jetbrains-toolbox
  ];

  virtualisation.docker = {
    enable = true;
    enableOnBoot = false;
  };
}
