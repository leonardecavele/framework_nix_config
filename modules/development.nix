{
  prefs,
  lib,
  pkgs,
  ...
}:
{
  programs.git = {
    enable = true;
    config = {
      init.defaultBranch = "main";
      core.editor = "nvim";
      merge.tool = "nvimdiff";
    };
  };

  environment.systemPackages =
    with pkgs;
    [
      (lib.hiPrio gcc)
      gdb
      valgrind
      strace
      ltrace
      go
      gopls
      delve
      nodejs
      typescript_5
      typescript-language-server
      vscode-langservers-extracted
      gnumake
      cmake
      pkg-config
      python3
    ]
    ++ lib.optional prefs."development.bear" bear
    ++ lib.optional prefs."development.clang" clang
    ++ lib.optionals prefs."development.rust" [
      rustc
      cargo
      rustfmt
      clippy
      rust-analyzer
    ];

  # The Nixpkgs standard library sources live outside rustc's sysroot.
  environment.sessionVariables = lib.optionalAttrs prefs."development.rust" {
    RUST_SRC_PATH = "${pkgs.rustPlatform.rustLibSrc}";
  };

  virtualisation.docker = {
    enable = prefs."development.docker";
    enableOnBoot = false;
  };
}
