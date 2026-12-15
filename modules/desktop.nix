{
  prefs,
  generated,
  lib,
  pkgs,
  ...
}:
let
  inherit (import ./preferences.nix { inherit lib; }) schema;
  handlers = lib.concatMapAttrs (
    key: spec: lib.genAttrs (spec.mime or [ ]) (_: prefs.${key})
  ) schema.settings;
  # FS_GENERAL_THEME is web-only. Change the desktop default before user settings are loaded.
  feishin = pkgs.feishin.overrideAttrs (old: {
    postPatch = old.postPatch + ''
      substituteInPlace src/renderer/store/settings.store.ts \
        --replace-fail 'theme: AppTheme.DEFAULT_DARK,' 'theme: AppTheme.DEFAULT_LIGHT,'
    '';
  });
  vimium = pkgs.fetchurl {
    name = "vimium-2.4.2.xpi";
    url = "https://addons.mozilla.org/firefox/downloads/file/4717567/vimium_ff-2.4.2.xpi";
    sha256 = "131e2a67580e7ae9125ab19781159e61409fac47b441fc2782aab76396ead196";
  };
in
{
  programs = {
    sway = {
      enable = true;
      wrapperFeatures.gtk = true;
      extraPackages =
        with pkgs;
        [
          jq
          bluetuith
          wiremix
          bluez
          brightnessctl
          grim
          slurp
          swayidle
          swaylock
          awww
          wl-clipboard
          wofi
          mako
          wireplumber
          libnotify
          soteria
        ]
        ++ lib.optionals prefs."applications.feishin" [
          (if prefs."applications.lightPlayer" then feishin else pkgs.feishin)
          pkgs.playerctl
        ];
    };
    bash.loginShellInit = ''
      case $- in
        *i*)
          if [ -n "''${BASH_VERSION:-}" ] && shopt -q login_shell &&
             [ "$USER" = leona ] && [ -z "''${SSH_CONNECTION:-}''${SSH_TTY:-}''${WAYLAND_DISPLAY:-}''${DISPLAY:-}" ] &&
             [ "$(tty)" = /dev/tty1 ] && [ -z "''${FRAMEWORK_SWAY_STARTED:-}" ]; then
            export FRAMEWORK_SWAY_STARTED=1
            # Keep the session target and lock hooks even with a legacy Sway config.
            sway --config /etc/sway/config
          fi
          ;;
      esac
    '';
    dconf.profiles.user.databases = [
      {
        settings."org/gnome/desktop/interface" = {
          color-scheme = "prefer-light";
          gtk-theme = "Adwaita";
        };
      }
    ];
    firefox = {
      enable = true;
      preferencesStatus = "default";
      preferences = {
        "layout.css.prefers-color-scheme.content-override" = if prefs."applications.lightWeb" then 1 else 2;
        "ui.systemUsesDarkTheme" = 0;
        "widget.use-xdg-desktop-portal.file-picker" = 1;
      };
      policies.ExtensionSettings = lib.optionalAttrs prefs."applications.vimium" {
        "{d7742d87-e61d-4b78-b8a1-b469842139fa}" = {
          installation_mode = "normal_installed";
          install_url = "file://${vimium}";
        };
      };
    };
  };

  environment = {
    etc."framework/sway/place-browser.sh".source = ../config/sway/place-browser.sh;
    etc."sway/config".source = "${generated}/sway/config";
    sessionVariables = {
      QT_STYLE_OVERRIDE = "Fusion";
      MOZ_ENABLE_WAYLAND = "1";
    };
  };

  xdg.terminal-exec = {
    enable = true;
    settings.default = [ "kitty.desktop" ];
  };
  xdg.mime.defaultApplications = handlers;
  environment.etc."framework/mime.json".text = builtins.toJSON handlers;
  nixpkgs.config.allowUnfreePredicate =
    pkg:
    builtins.elem (lib.getName pkg) [
      "discord"
      "discord-unwrapped"
    ];
  environment.systemPackages = with pkgs; [
    discord
    imv
    mpv
    zathura
    swappy
    wf-recorder
    glib
    xdg-utils
  ];

  # Sway starts Soteria inside the logind session that requests authentication.
  security.polkit.enable = true;
  security.rtkit.enable = true;
  hardware.bluetooth = {
    enable = true;
    powerOnBoot = false;
  };
  services = {
    udisks2.enable = true;
    # Feishin uses libsecret for saved passwords. Unlock the keyring at TTY login.
    gnome.gnome-keyring.enable = true;
    gnome.gcr-ssh-agent.enable = false;
    pipewire = {
      enable = true;
      wireplumber.enable = true;
      alsa.enable = true;
      pulse.enable = true;
    };
    power-profiles-daemon.enable = true;
    logind.settings.Login.HandleLidSwitch = "suspend";
  };

  fonts.packages = with pkgs; [
    cascadia-code
    noto-fonts-cjk-sans
  ];
  fonts.fontconfig.defaultFonts.monospace = [
    prefs."appearance.font"
    "Noto Sans Mono CJK JP"
  ];
}
