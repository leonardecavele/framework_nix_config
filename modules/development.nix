{ lib, pkgs, ... }:
{
  environment.systemPackages = with pkgs; [
    (lib.hiPrio gcc)
    clang
    gdb
    gnumake
    cmake
    pkg-config
    python3
    rustup
  ];

  virtualisation.docker = {
    enable = true;
    enableOnBoot = false;
  };
}
