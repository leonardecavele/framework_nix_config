{ pkgs, ... }:
let
  minegrub = pkgs.fetchFromGitHub {
    owner = "Lxtharia";
    repo = "minegrub-theme";
    rev = "913bb3bbcc19f3b302a4db7867f1c98d687a7b97";
    hash = "sha256-8C4wtBcnRtmKk4uzVXfA6peywUYGMN+jvVOZoCgVnac=";
  };
in
{
  boot.loader = {
    timeout = 5;
    efi.canTouchEfiVariables = true;
    grub = {
      enable = true;
      efiSupport = true;
      device = "nodev";
      configurationLimit = 8;

      # Use Minegrub's three-entry bar position. Scroll both menu layers
      # after three rows so the generations never cover the bar.
      theme = pkgs.runCommand "minegrub-theme" { } ''
        cd ${minegrub}/minegrub
        mkdir -p "$out"
        cp -r ../LICENSE assets *.png *.pf2 "$out/"
        substitute theme.txt "$out/theme.txt" \
          --replace-fail 'top = 40%+314' 'top = 40%+242' \
          --replace-fail 'height = 500' 'height = 216'
      '';
      splashImage = null;

      # Extract the device, e.g. (hd0,gpt1), from the directory GRUB started in.
      # Look for Windows on this ESP only, never on a different disk.
      extraEntries = ''
        insmod regexp
        if regexp --set=1:esp '^([(][^)]+[)])' "$cmdpath"; then
          set windows_efi="$esp/EFI/Microsoft/Boot/bootmgfw.efi"
          if [ -f "$windows_efi" ]; then
            menuentry "Windows 11" --class windows {
              insmod chain
              chainloader "$windows_efi"
            }
          fi
        fi
      '';

      # NixOS hard-codes the titles. Keep the generation number, date and
      # version visible without changing the order or the boot commands.
      extraInstallCommands = ''
        ${pkgs.gnused}/bin/sed -i \
          -e 's/^menuentry "NixOS" /menuentry "NixOS — Current generation" /' \
          -e 's/^submenu "NixOS - All configurations" /submenu "NixOS — Previous generations" /' \
          -e 's/^menuentry "NixOS - Configuration \([0-9]\+\) (/menuentry "#\1 (/' \
          /boot/grub/grub.cfg
      '';
    };
  };
}
