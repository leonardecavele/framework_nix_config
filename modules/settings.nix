{ pkgs, lib, ... }:
let
  inherit (import ./preferences.nix { inherit lib; }) prefs catalog;
  source = lib.cleanSourceWith {
    src = ../tools/framework-settings;
    filter =
      path: type:
      (
        type == "directory"
        && builtins.elem (builtins.baseNameOf path) [
          "framework_settings"
          "previews"
        ]
      )
      || (
        type == "regular"
        && (
          lib.hasSuffix ".py" path
          || builtins.baseNameOf path == "settings.tcss"
          || (builtins.baseNameOf (dirOf path) == "previews" && lib.hasSuffix ".png" path)
        )
      );
  };
  python = pkgs.python3.withPackages (ps: [ ps.pillow ]);
  appPython = pkgs.python3.withPackages (ps: [
    ps.secretstorage
    ps.textual
    ps.pillow
  ]);
  # A project shell must not shadow the programs used for privileged operations.
  command =
    name: args:
    pkgs.writeShellScriptBin name ''
      export PATH=/run/wrappers/bin:/run/current-system/sw/bin:"$PATH"
      exec ${appPython}/bin/python -I ${source}/main.py ${args} "$@"
    '';
  # Do not recursively copy the clone, user profiles or unselected imports.
  asset =
    id:
    if !lib.hasPrefix "local-" id then
      "-"
    else
      let
        path = ../settings/local + "/${id}";
        allowed =
          file: type:
          (type == "directory" && builtins.match "[A-Za-z0-9_-]+" (baseNameOf file) != null)
          || (
            type == "regular"
            && builtins.match "[A-Za-z0-9_.-]+[.](png|jpg|jpeg|pf2)|theme[.]txt" (baseNameOf file) != null
          );
      in
      assert
        (builtins.readDir ../settings).local == "directory"
        && (builtins.readDir ../settings/local).${id} == "directory";
      builtins.path {
        inherit path;
        filter = allowed;
        name = id;
      };
  xdgTemplates = [
    "kitty/kitty.conf"
    "wofi/style.css"
    "btop/btop.conf"
    "lazygit/config.yml"
    "yazi/theme.toml"
    "macchina/themes/Framework.toml"
    "btop/themes/framework.theme"
    "zellij/config.kdl"
    "mako/config"
    "swaylock/config"
  ];
  templates = xdgTemplates ++ [
    "kitty/floating.conf"
    "sway/config"
    "sway/watch-outputs.sh"
    "bash/interactive.bash"
  ];
  generated = pkgs.runCommand "framework-config" { } ''
    mkdir -p settings
    cp -r ${../settings/palettes} settings/palettes
    cp ${../settings/schema.json} settings/schema.json
    cp ${../settings/themes.json} settings/themes.json
    cp ${../settings/preferences.json} settings/preferences.json
    ${lib.concatMapStringsSep "\n" (
      file: "install -Dm444 ${../config + "/${file}"} templates/${file}"
    ) templates}
    PYTHONPATH=${source} ${python}/bin/python -m framework_settings.render \
      "$out" ${asset prefs."appearance.wallpaper"} ${asset prefs."bootloader.theme"}
  '';
in
{
  _module.args = {
    inherit prefs generated xdgTemplates;
    backupJob = command "framework-backup" "--scheduled";
    grubTheme = import ./grub-theme.nix {
      inherit
        pkgs
        prefs
        catalog
        generated
        source
        python
        ;
    };
  };
  environment.systemPackages = [
    (command "framework-settings" "")
    (command "framework-config" "--config")
    (lib.hiPrio (command "open" "--open"))
    (command "framework-window" "--window")
  ];
  environment.etc = {
    "framework/palette.json".source = "${generated}/palette.json";
    "framework/kitty/floating.conf".source = "${generated}/kitty/floating.conf";
    "framework/ideavimrc".source = "${generated}/ideavimrc";
    "framework/settings.json".source = "${generated}/settings.json";
    "framework/repository".text = toString ../.;
  };
}
