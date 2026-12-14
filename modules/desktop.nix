{ pkgs, ... }:
let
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
  programs.sway = {
    enable = true;
    wrapperFeatures.gtk = true;
    extraPackages = with pkgs; [
      jq brightnessctl grim slurp swayidle swaylock awww wl-clipboard wofi mako
      wireplumber libnotify soteria feishin playerctl
    ];
  };
  environment.etc."devbook/sway/place-browser.sh".source = ../config/sway/place-browser.sh;
  environment.etc."sway/config".source = ../config/sway/config;
  programs.bash.loginShellInit = ''
    case $- in
      *i*)
        if [ -n "''${BASH_VERSION:-}" ] && shopt -q login_shell &&
           [ "$USER" = leona ] && [ -z "''${SSH_CONNECTION:-}''${SSH_TTY:-}''${WAYLAND_DISPLAY:-}''${DISPLAY:-}" ] &&
           [ "$(tty)" = /dev/tty1 ] && [ -z "''${DEVBOOK_SWAY_STARTED:-}" ]; then
          export DEVBOOK_SWAY_STARTED=1
          # Keep the session target and lock hooks even with a legacy Sway config.
          sway --config /etc/sway/config
        fi
        ;;
    esac
  '';

  xdg.terminal-exec = {
    enable = true;
    settings.default = [ "kitty.desktop" ];
  };
  xdg.mime.defaultApplications = {
    "inode/directory" = "yazi.desktop";
    "application/pdf" = "firefox.desktop";
    "x-scheme-handler/http" = "firefox.desktop";
    "x-scheme-handler/https" = "firefox.desktop";
  };

  # Sway starts Soteria inside the logind session that requests authentication.
  security.polkit.enable = true;
  # Feishin uses libsecret for saved passwords. Unlock the keyring at TTY login.
  services.gnome.gnome-keyring.enable = true;
  services.gnome.gcr-ssh-agent.enable = false;
  security.rtkit.enable = true;
  services.pipewire = {
    enable = true;
    wireplumber.enable = true;
    alsa.enable = true;
    pulse.enable = true;
  };
  services.power-profiles-daemon.enable = true;
  services.logind.settings.Login.HandleLidSwitch = "suspend";
  programs.dconf.profiles.user.databases = [ {
    settings."org/gnome/desktop/interface" = {
      color-scheme = "prefer-light";
      gtk-theme = "Adwaita";
    };
  } ];
  environment.sessionVariables = {
    QT_STYLE_OVERRIDE = "Fusion";
    MOZ_ENABLE_WAYLAND = "1";
  };
  fonts.packages = with pkgs; [ cascadia-code noto-fonts-cjk-sans ];
  fonts.fontconfig.defaultFonts.monospace = [ "Cascadia Mono" "Noto Sans Mono CJK JP" ];

  programs.firefox = {
    enable = true;
    preferencesStatus = "default";
    preferences = {
      "layout.css.prefers-color-scheme.content-override" = 1;
      "ui.systemUsesDarkTheme" = 0;
      "widget.use-xdg-desktop-portal.file-picker" = 1;
    };
    policies.ExtensionSettings."{d7742d87-e61d-4b78-b8a1-b469842139fa}" = {
      installation_mode = "normal_installed";
      install_url = "file://${vimium}";
    };
  };
}
