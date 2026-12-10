{ pkgs ? import <nixpkgs> { } }:
pkgs.mkShell {
  nativeBuildInputs = with pkgs; [ rustup pkg-config gdb ];
  buildInputs = [ pkgs.openssl ];
}
