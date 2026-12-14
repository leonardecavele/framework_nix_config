{
  pkgs ? import <nixpkgs> { },
}:
pkgs.mkShell {
  nativeBuildInputs = with pkgs; [
    rustc
    cargo
    rustfmt
    clippy
    rust-analyzer
    pkg-config
    gdb
  ];
  RUST_SRC_PATH = "${pkgs.rustPlatform.rustLibSrc}";
  buildInputs = [ pkgs.openssl ];
}
