{
  pkgs ? import <nixpkgs> { },
}:
pkgs.mkShell {
  nativeBuildInputs = with pkgs; [
    (python3.withPackages (ps: [ ps.pytest ]))
    pkg-config
  ];
  buildInputs = [ pkgs.sqlite ];
}
