{ config, pkgs, ... }:
let
  swayRunning = "${config.programs.sway.package}/bin/swaymsg -q -t get_version";
  lock = "${pkgs.systemd}/bin/systemctl --user start swaylock.service";
  # FS_GENERAL_THEME is web-only. Change the desktop default before user settings are loaded.
  feishin = pkgs.feishin.overrideAttrs (old: {
    postPatch = old.postPatch + ''
      substituteInPlace src/renderer/store/settings.store.ts \
        --replace-fail 'theme: AppTheme.DEFAULT_DARK,' 'theme: AppTheme.DEFAULT_LIGHT,'
    '';
  });
  wallpaper = pkgs.fetchurl {
    name = "mars-express.jpg";
    url = "https://static0.polygonimages.com/wordpress/wp-content/uploads/chorus/uploads/chorus_asset/file/25430839/Mars_Express_04____Everybody_On_Deck___GKIDS.jpg";
    sha256 = "5b666055a586663c5d3f1b5f1f09364081d0ecf855ed66ac3908357f25578694";
  };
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
  environment.etc."wallpapers/mars-express.jpg".source = wallpaper;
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

  # Keep the active lock alive if the idle watcher is restarted.
  systemd.user.services.swaylock = {
    description = "Lock the Sway session";
    partOf = [ "sway-session.target" ];
    serviceConfig = {
      # --daemonize returns only once the compositor has locked the session.
      Type = "forking";
      ExecStart = "${pkgs.swaylock}/bin/swaylock --daemonize --config /etc/devbook/swaylock/config";
    };
  };

  systemd.user.services.swayidle = {
    description = "Lock Sway after ten minutes or before sleep";
    wantedBy = [ "sway-session.target" ];
    partOf = [ "sway-session.target" ];
    serviceConfig = {
      ExecCondition = swayRunning;
      ExecStart = "${pkgs.swayidle}/bin/swayidle -w timeout 600 '${lock}' before-sleep '${lock}'";
      Restart = "always";
      RestartSec = 2;
    };
  };

  systemd.user.services.wallpaper = {
    description = "Mars Express wallpaper";
    wantedBy = [ "sway-session.target" ];
    partOf = [ "sway-session.target" ];
    path = [ pkgs.awww ];
    serviceConfig = {
      # A crashed compositor can leave sway-session.target active.
      ExecCondition = swayRunning;
      # awww-daemon signals READY=1 once its Wayland connection and socket exist.
      Type = "notify";
      ExecStart = "${pkgs.awww}/bin/awww-daemon --layer background --no-cache";
      ExecStartPost = "${pkgs.awww}/bin/awww img --resize crop --transition-type none ${wallpaper}";
      TimeoutStartSec = 30;
      Restart = "on-failure";
      RestartSec = 2;
    };
  };
}
