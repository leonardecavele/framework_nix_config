{ pkgs, ... }:
let
  minegrub = pkgs.fetchFromGitHub {
    owner = "Lxtharia";
    repo = "minegrub-theme";
    rev = "913bb3bbcc19f3b302a4db7867f1c98d687a7b97";
    hash = "sha256-8C4wtBcnRtmKk4uzVXfA6peywUYGMN+jvVOZoCgVnac=";
  };
  splashPython = pkgs.python3.withPackages (ps: [ ps.pillow ]);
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
      gfxmodeEfi = "1920x1080,1600x900,1280x800,1280x720,1024x768,auto";

      theme = pkgs.runCommand "minegrub-theme" { } ''
        cp -r ${minegrub}/minegrub .
        cd minegrub
        chmod u+w . logo.png update_theme.py

        # Render only the splash. GRUB squeezes the whole 1200px canvas on
        # narrow displays, so trim transparent margins but keep the x=400 anchor.
        substituteInPlace update_theme.py \
          --replace-fail '    update_background(bg_file)' "" \
          --replace-fail '    update_package_count()' "" \
          --replace-fail 'new.save(f"{themedir}/logo.png")' \
            'new.crop((0, *new.getbbox()[1:])).save(f"{themedir}/logo.png")'
        ${splashPython}/bin/python update_theme.py "" 'I use NixOS btw!!'

        mkdir -p "$out"
        cp -r ${minegrub}/LICENSE assets *.png *.pf2 "$out/"
        echo 'desktop-image-scale-method: "crop"' > layout.txt
        cat theme.txt >> layout.txt

        # GRUB enforces a three-row minimum. Scroll both layers at 3 x 72px.
        # Minegrub positions the options bar at 72px per entry plus 26px.
        substitute layout.txt "$out/theme.txt" \
          --replace-fail 'top = 0' 'top = 8%' \
          --replace-fail 'height = 500' 'height = 216' \
          --replace-fail 'top = 40%+314' 'top = 40%+170'
        substitute "$out/theme.txt" "$out/theme.txt.full" \
          --replace-fail 'top = 40%+170' 'top = 40%+242'
      '';
      splashImage = null;

      # Extract the device, e.g. (hd0,gpt1), from the directory GRUB started in.
      # Look for Windows on this ESP only, never on a different disk.
      extraEntries = ''
        set full_theme="''${theme}.full"
        export full_theme
        insmod regexp
        if regexp --set=1:esp '^([(][^)]+[)])' "$cmdpath"; then
          set windows_efi="$esp/EFI/Microsoft/Boot/bootmgfw.efi"
          if [ -f "$windows_efi" ]; then
            set theme="$full_theme"
            menuentry "Windows 11" --class windows {
              insmod chain
              chainloader "$windows_efi"
            }
          fi
        fi
      '';

      # Use the full layout inside the submenu even on Linux-only machines.
      # Keep the generation number, date and release inside the 600px buttons.
      extraInstallCommands = ''
        ${pkgs.gnused}/bin/sed -i \
          -e 's/^menuentry "NixOS" /menuentry "NixOS — Current generation" /' \
          -e '/^submenu "NixOS - All configurations" /a\  set theme="$full_theme"' \
          -e 's/^submenu "NixOS - All configurations" /submenu "NixOS — Previous generations" /' \
          -e 's/^menuentry "NixOS - Configuration \([0-9]\+\) (/menuentry "#\1 (/' \
          -e '/^menuentry "#[0-9]\+ (/s/\.[0-9a-f]\{12\})" /)" /' \
          /boot/grub/grub.cfg
      '';
    };
  };
}
