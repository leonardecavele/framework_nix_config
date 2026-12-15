{
  pkgs ? import <nixpkgs> { },
}:
pkgs.mkShell {
  nativeBuildInputs = with pkgs; [
    nodejs
    typescript-language-server
    vscode-langservers-extracted
  ];
}
