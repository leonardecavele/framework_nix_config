{ lib, pkgs, ... }:
{
  programs.git = {
    enable = true;
    config = {
      init.defaultBranch = "main";
      core.editor = "nvim";
      merge.tool = "nvimdiff";
    };
  };

  environment.systemPackages = with pkgs; [
    (lib.hiPrio gcc)
    clang
    gdb
    gnumake
    cmake
    bear
    pkg-config
    python3

    rustc
    cargo
    rustfmt
    clippy
    rust-analyzer
  ];

  # The Nixpkgs standard library sources live outside rustc's sysroot.
  environment.sessionVariables.RUST_SRC_PATH = "${pkgs.rustPlatform.rustLibSrc}";

  virtualisation.docker = {
    enable = true;
    enableOnBoot = false;
  };
}
