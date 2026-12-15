# nix-build tests/grub-themes.nix --no-out-link
{
  pkgs ? import <nixpkgs> { },
}:
let
  inherit (import ../modules/preferences.nix { inherit (pkgs) lib; }) catalog;
  python = pkgs.python3.withPackages (ps: [ ps.pillow ]);
  build =
    theme: resolution: layout:
    import ../modules/grub-theme.nix {
      inherit pkgs catalog python;
      source = ../tools/framework-settings;
      generated = null;
      prefs = {
        "bootloader.theme" = theme;
        "bootloader.resolution" = resolution;
        "bootloader.particle" = layout;
        "bootloader.splash" = "I use NixOS btw!!";
      };
    };
  themes =
    map (id: build id "1920x1080" "sidebar") (builtins.attrNames (removeAttrs catalog [ "standard" ]))
    ++ map (id: build id "1280x720" "sidebar") [
      "crt"
      "marathon"
    ]
    ++ map (id: build id "1024x768" "window") [
      "bsol"
      "particle"
    ]
    ++ map (size: build "particle" size "window") [
      "1920x1080"
      "2560x1440"
      "3840x2160"
    ]
    ++ map (size: build "marathon" size "sidebar") [
      "1600x900"
      "2560x1440"
    ]
    ++ map (size: build "crt" size "sidebar") [
      "1024x768"
      "2560x1440"
    ];
in
pkgs.runCommand "check-grub-resources" { } ''
  ${python}/bin/python ${./grub-resources.py} ${pkgs.lib.escapeShellArgs themes}
  touch "$out"
''
