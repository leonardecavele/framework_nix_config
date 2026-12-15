{
  pkgs,
  prefs,
  catalog,
  generated,
  source,
  python,
}:
let
  theme = prefs."bootloader.theme";
  resolution = prefs."bootloader.resolution";
  layout = prefs."bootloader.particle";
  variant =
    if theme == "particle" then
      layout
    else if theme != "crt" then
      "default"
    else if
      builtins.elem resolution [
        "1024x768"
        "1280x800"
        "1280x720"
      ]
    then
      "1024x768"
    else if resolution == "2560x1440" then
      resolution
    else
      "1920x1080";
  archive =
    size:
    import ./theme-source.nix {
      inherit pkgs;
      asset = catalog.${theme}.assets.${size};
    };
  # The small CRT font fits 720p. Its archive only contains a 4:3 bezel.
  wideCrt = pkgs.lib.optionalString (theme == "crt" && resolution == "1280x720") (
    archive "1920x1080"
  );
  minegrub = pkgs.fetchFromGitHub {
    owner = "Lxtharia";
    repo = "minegrub-theme";
    rev = catalog.minegrub.version;
    inherit (catalog.minegrub) hash;
  };
in
if theme == "standard" then
  null
else if pkgs.lib.hasPrefix "local-" theme then
  "${generated}/theme"
else if theme != "minegrub" then
  pkgs.runCommand "grub-${theme}" { } ''
    cd ${source}
    ${python}/bin/python -m framework_settings.themes ${archive variant} ${theme} ${resolution} ${layout} "$out" ${wideCrt}
  ''
else
  pkgs.runCommand "minegrub-theme" { } ''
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
    ${python}/bin/python update_theme.py "" ${pkgs.lib.escapeShellArg prefs."bootloader.splash"}

    mkdir -p "$out"
    cp -r ${minegrub}/LICENSE assets *.png *.pf2 "$out/"
    echo 'desktop-image-scale-method: "crop"' > layout.txt
    cat theme.txt >> layout.txt

    # GRUB enforces a three-row minimum. Scroll both layers at 3 x 72px.
    # Minegrub positions the options bar at 72px per entry plus 26px.
    substitute layout.txt "$out/theme.txt" \
      --replace-fail '647 Packages Installed' 'NixOS' \
      --replace-fail 'top = 0' 'top = 8%' \
      --replace-fail 'height = 500' 'height = 216' \
      --replace-fail 'top = 40%+314' 'top = 40%+170'
    substitute "$out/theme.txt" "$out/theme.txt.full" \
      --replace-fail 'top = 40%+170' 'top = 40%+242'
  ''
