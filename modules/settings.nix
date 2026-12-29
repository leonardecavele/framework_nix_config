{ pkgs, lib, ... }:
let
  inherit (import ./preferences.nix { inherit lib; }) prefs catalog;
  tasks = pkgs.stdenv.mkDerivation {
    name = "framework-waybar-tasks";
    dontUnpack = true;
    nativeBuildInputs = [ pkgs.pkg-config ];
    buildInputs = [ pkgs.gtk3 ];
    buildPhase = ''
      $CC -shared -fPIC -Wall -Werror -o tasks.so \
        -I${pkgs.waybar.src}/resources/custom_modules/cffi_example \
        ${../config/waybar/tasks.c} $(pkg-config --cflags --libs gtk+-3.0)
    '';
    installPhase = "install -Dm755 tasks.so $out/lib/tasks.so";
  };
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
          || builtins.elem (builtins.baseNameOf path) [
            "settings.tcss"
            "desktop.css"
          ]
          || (builtins.baseNameOf (dirOf path) == "previews" && lib.hasSuffix ".png" path)
        )
      );
  };
  # Editing a window must not invalidate the editor wrapper or GRUB theme.
  # These are the Python imports of the two build-time entry points.
  builderSource =
    modules:
    lib.fileset.toSource {
      root = ../tools/framework-settings;
      fileset = lib.fileset.unions (
        map (name: ../tools/framework-settings/framework_settings + "/${name}.py") (
          [
            "__init__"
            "resources"
          ]
          ++ modules
        )
      );
    };
  renderSource = builderSource [
    "render"
    "model"
    "palette"
    "bindings"
    "ideavim"
  ];
  python = pkgs.python3.withPackages (ps: [ ps.pillow ]);
  appPython = pkgs.python3.withPackages (ps: [
    ps.pygobject3
    ps.pycairo
    ps.secretstorage
    ps.textual
    ps.pillow
  ]);
  typelibs = lib.makeSearchPath "lib/girepository-1.0" (
    with pkgs;
    [
      gtk4
      gtk4-layer-shell
      (lib.getLib glib)
      (lib.getLib pango)
      gdk-pixbuf
      graphene
      harfbuzz
      gobject-introspection
    ]
  );
  # Gtk.FileDialog needs the compiled schemas even without a settings portal.
  gtkData = lib.concatMapStringsSep ":" pkgs.glib.getSchemaDataDirPath [
    pkgs.gtk4
    pkgs.gsettings-desktop-schemas
  ];
  gtkEnvironment = ''
    export FRAMEWORK_LAYER_SHELL=${pkgs.gtk4-layer-shell}/lib/libgtk4-layer-shell.so
    export XDG_DATA_DIRS="${gtkData}:''${XDG_DATA_DIRS:-/run/current-system/sw/share}"
  '';
  # A project shell must not shadow the programs used for privileged operations.
  command =
    name: args:
    pkgs.writeShellScriptBin name ''
      export PATH=/run/wrappers/bin:/run/current-system/sw/bin:"$PATH"
      export FRAMEWORK_PALETTE=${generated}/palette.json
      export FRAMEWORK_ASKPASS=${pkgs.openssh-askpass}/libexec/gtk-ssh-askpass
      export GI_TYPELIB_PATH=${typelibs}
      ${lib.optionalString (lib.elem name [
        "framework-settings"
        "framework-config"
        "framework-window"
      ]) gtkEnvironment}
      ${lib.optionalString (name == "framework-window") ''
        case "$1" in
          menu|search|quick|projects|settings|more|calendar)
            # A timed-out toggle can already be queued. Choose the receiver
            # before sending it, otherwise the fallback closes the new panel.
            if ${pkgs.glib.bin}/bin/gdbus wait --session --timeout 1 org.framework.Desktop; then
              exec ${pkgs.glib.bin}/bin/gapplication action org.framework.Desktop show "['$1']"
            fi
            ;;
        esac
      ''}
      exec ${appPython}/bin/python -I ${source}/main.py ${args} "$@"
    '';
  desktop =
    name: title: icon:
    pkgs.makeDesktopItem {
      inherit name icon;
      desktopName = title;
      exec = name;
      categories = [ "Settings" ];
    };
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
    "waybar/config.json"
    "waybar/style.css"
    "sway/config"
    "sway/watch-outputs.sh"
    "bash/interactive.bash"
  ];
  guiCheck = pkgs.runCommand "framework-check-gtk" { } ''
    # Test the launcher's GI paths without writing to a user font cache.
    export XDG_CACHE_HOME="$TMPDIR/cache"
    ${gtkEnvironment}
    GI_TYPELIB_PATH=${typelibs} PYTHONPATH=${source} ${appPython}/bin/python -B - <<'PY'
    import ctypes, gi, os
    ctypes.CDLL(os.environ["FRAMEWORK_LAYER_SHELL"], mode=ctypes.RTLD_GLOBAL)
    gi.require_version("Gtk4LayerShell", "1.0")
    from framework_settings import gtk_settings, gtk_config, gtk_projects, gtk_motion
    from gi.repository import Gio, Gtk4LayerShell
    schemas = Gio.SettingsSchemaSource.get_default()
    assert schemas and schemas.lookup("org.gtk.gtk4.Settings.FileChooser", True)
    PY
    touch "$out"
  '';
  generated = pkgs.runCommand "framework-config" { } ''
    mkdir -p settings
    mkdir -p templates
    cp -r ${../config/icons} templates/icons
    cp -r ${../settings/palettes} settings/palettes
    cp ${../settings/schema.json} settings/schema.json
    cp ${../settings/themes.json} settings/themes.json
    cp ${../settings/preferences.json} settings/preferences.json
    ${lib.concatMapStringsSep "\n" (
      file: "install -Dm444 ${../config + "/${file}"} templates/${file}"
    ) templates}
    PYTHONPATH=${renderSource} ${python}/bin/python -m framework_settings.render \
      "$out" ${asset prefs."appearance.wallpaper"} ${asset prefs."bootloader.theme"}
  '';
in
{
  system.checks = [ guiCheck ];
  _module.args = {
    inherit prefs generated xdgTemplates;
    editorInit = command "framework-editor-defaults" "--jetbrains";
    backupJob = command "framework-backup" "--scheduled";
    updateJob = command "framework-update" "--prepare-update";
    grubTheme = import ./grub-theme.nix {
      source = builderSource [ "themes" ];
      inherit
        pkgs
        prefs
        catalog
        generated
        python
        ;
    };
  };
  environment.systemPackages = [
    (desktop "framework-settings" "Framework Settings" "preferences-system")
    (desktop "framework-config" "Framework Config" "preferences-desktop-theme")
    (pkgs.makeDesktopItem {
      name = "framework-updates";
      desktopName = "Framework Updates";
      exec = "framework-config --gui --section updates";
      icon = "system-software-update";
      categories = [ "Settings" ];
    })
    (command "framework-settings" "")
    (command "framework-config" "--config")
    (lib.hiPrio (command "open" "--open"))
    (command "framework-window" "--window")
  ];
  environment.etc = {
    "framework/palette.json".source = "${generated}/palette.json";
    "framework/icons".source = "${generated}/icons";
    "framework/tasks.so" = lib.mkIf prefs."appearance.bar" { source = "${tasks}/lib/tasks.so"; };
    "framework/waybar".source = "${generated}/waybar";
    "framework/kitty/floating.conf".source = "${generated}/kitty/floating.conf";
    "framework/ideavimrc".source = "${generated}/ideavimrc";
    "framework/settings.json".source = "${generated}/settings.json";
    "framework/repository".text = toString ../.;
  };
}
