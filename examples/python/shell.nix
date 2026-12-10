{ pkgs ? import <nixpkgs> { } }:
pkgs.mkShell {
  nativeBuildInputs = with pkgs; [ python3 pkg-config ];
  buildInputs = [ pkgs.sqlite ];
}
