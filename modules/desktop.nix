{ pkgs, ... }:
let
  wallpaper = ../assets/wallpapers/mars-express.jpg;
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
      jq brightnessctl grim slurp swayidle swaylock swaybg wl-clipboard wofi mako
      wireplumber libnotify
    ];
  };
  environment.etc."sway/config".source = ../config/sway/config;
  programs.bash.loginShellInit = ''
    case $- in
      *i*)
        if [ -n "''${BASH_VERSION:-}" ] && shopt -q login_shell &&
           [ "$USER" = leona ] && [ -z "''${SSH_CONNECTION:-}''${SSH_TTY:-}''${WAYLAND_DISPLAY:-}''${DISPLAY:-}" ] &&
           [ "$(tty)" = /dev/tty1 ] && [ -z "''${DEVBOOK_SWAY_STARTED:-}" ]; then
          export DEVBOOK_SWAY_STARTED=1
          sway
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

  security.soteria.enable = true;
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

  systemd.user.services.wallpaper = pkgs.lib.mkIf (builtins.pathExists wallpaper) {
    description = "Mars Express wallpaper";
    wantedBy = [ "sway-session.target" ];
    partOf = [ "sway-session.target" ];
    path = [ pkgs.awww pkgs.coreutils ];
    serviceConfig.ExecStart = "${pkgs.awww}/bin/awww-daemon --layer bottom";
    postStart = ''
      for attempt in $(seq 1 50); do
        if awww query >/dev/null 2>&1; then
          exec awww img --resize crop --transition-type none ${wallpaper}
        fi
        sleep 0.1
      done
      exit 1
    '';
  };
}
