{ lib, pkgs, ... }:
let
  clionPackage =
    if (pkgs.clion.meta.knownVulnerabilities or [ ]) == [ ] then
      pkgs.clion
    else
      pkgs.jetbrains-toolbox;
in
{
  nixpkgs.config.allowUnfreePackages = [
    "clion"
    "jetbrains-toolbox"
    "pycharm"
    "intellij-idea"
    "rust-rover"
  ];

  environment.systemPackages = with pkgs; [
    (lib.hiPrio gcc)
    clang
    gdb
    gnumake
    cmake
    pkg-config
    python3
    rustup
    pycharm
    intellij-idea
    rust-rover
    clionPackage
  ];

  virtualisation.docker = {
    enable = true;
    enableOnBoot = false;
  };
}
