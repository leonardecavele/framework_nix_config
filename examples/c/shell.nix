{
  pkgs ? import <nixpkgs> { },
}:
pkgs.mkShell {
  nativeBuildInputs = with pkgs; [
    cmake
    gdb
    gnumake
    pkg-config
  ];
  buildInputs = [ pkgs.zlib ];
}
