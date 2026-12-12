{ pkgs, ... }:
{
  boot.loader = {
    timeout = 5;
    efi.canTouchEfiVariables = true;
    grub = {
      enable = true;
      efiSupport = true;
      device = "nodev";
      configurationLimit = 8;

      theme = ../assets/grub/minecraft;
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
