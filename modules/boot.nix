{
  pkgs,
  lib,
  prefs,
  grubTheme,
  ...
}:
let
  mine = prefs."bootloader.theme" == "minegrub";
  narrow = prefs."bootloader.theme" == "marathon";
  preferred = prefs."bootloader.resolution";
  modes = [
    preferred
    "1600x900"
    "1280x800"
    "1280x720"
    "1024x768"
    "auto"
  ];
in
{
  boot.loader = {
    timeout = prefs."bootloader.timeout";
    efi.canTouchEfiVariables = true;
    grub = {
      enable = true;
      efiSupport = true;
      device = "nodev";
      configurationLimit = prefs."bootloader.generations";
      gfxmodeEfi = lib.concatStringsSep "," (lib.unique modes);
      theme = grubTheme;
      splashImage = null;

      # Only chainload the Microsoft loader on the same ESP.
      extraEntries =
        lib.optionalString mine ''
          set full_theme="''${theme}.full"
          export full_theme
        ''
        + ''
          insmod regexp
          if regexp --set=1:esp '^([(][^)]+[)])' "$cmdpath"; then
            set windows_efi="$esp/EFI/Microsoft/Boot/bootmgfw.efi"
            if [ -f "$windows_efi" ]; then
              ${lib.optionalString mine ''set theme="$full_theme"''}
              ${lib.optionalString (prefs."bootloader.default" == "windows") "set default=framework-windows"}
              menuentry "Windows 11" --class windows --id framework-windows {
                insmod chain
                chainloader "$windows_efi"
              }
            fi
          fi
        '';

      # Marathon repeats the title in a 16% sidebar. Keep the unique ID first.
      extraInstallCommands = ''
        ${pkgs.gnused}/bin/sed -i \
          -e 's/^menuentry "NixOS" /menuentry "${
            if narrow then "NixOS" else "NixOS — Current generation"
          }" /' \
          ${lib.optionalString mine ''-e '/^submenu "NixOS - All configurations" /a\  set theme="$full_theme"' ''}\
          -e 's/^submenu "NixOS - All configurations" /submenu "${
            if narrow then "Previous" else "NixOS — Previous generations"
          }" /' \
          -e 's/^menuentry "NixOS - Configuration \([0-9]\+\) (/menuentry "#\1 (/' \
          -e '/^menuentry "#[0-9]\+ (/s/\.[0-9a-f]\{12\})" /)" /' \
          ${lib.optionalString narrow ''-e 's/^menuentry "#\([0-9]\+\) ([0-9]\{4\}-\([0-9][0-9]-[0-9][0-9]\)[^"]*" /menuentry "#\1 \2" /' ''}\
          /boot/grub/grub.cfg
      '';
    };
  };
}
