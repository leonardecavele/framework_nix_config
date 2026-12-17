#Run the resulting regression test inside an isolated graphical session.
{
  pkgs ? import <nixpkgs> { },
}:
pkgs.stdenv.mkDerivation {
  name = "framework-waybar-check";
  dontUnpack = true;
  nativeBuildInputs = [ pkgs.pkg-config ];
  buildInputs = [ pkgs.gtk3 ];
  buildPhase = ''
    $CC -Wall -Werror -I${pkgs.waybar.src}/resources/custom_modules/cffi_example \
      -I${../config/waybar} ${./waybar.c} -o check-waybar $(pkg-config --cflags --libs gtk+-3.0)
  '';
  installPhase = "install -Dm755 check-waybar $out/bin/check-waybar";
}
