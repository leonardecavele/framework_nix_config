{
  prefs,
  lib,
  generated,
  config,
  pkgs,
  ...
}:
let
  swayRunning = "${config.programs.sway.package}/bin/swaymsg -q -t get_version";
  lock = "${pkgs.systemd}/bin/systemctl --user start swaylock.service";
  mars = pkgs.fetchurl {
    name = "mars-express.jpg";
    url = "https://static0.polygonimages.com/wordpress/wp-content/uploads/chorus/uploads/chorus_asset/file/25430839/Mars_Express_04____Everybody_On_Deck___GKIDS.jpg";
    sha256 = "5b666055a586663c5d3f1b5f1f09364081d0ecf855ed66ac3908357f25578694";
  };
  custom = prefs."appearance.wallpaper" != "mars-express";
  wallpaper = if custom then "${generated}/wallpaper" else mars;
  applyWallpaper = "${pkgs.awww}/bin/awww img --resize crop --transition-type none ${wallpaper}";
in
{
  # Keep the default available for local preview after a custom import.
  environment.etc = {
    "wallpapers/mars-express.jpg".source = mars;
    "framework/sway/watch-outputs.sh".source = "${generated}/sway/watch-outputs.sh";
  }
  // lib.optionalAttrs custom { "wallpapers/custom".source = wallpaper; };

  systemd.user.services = {
    # Keep the active lock alive if the idle watcher is restarted.
    swaylock = {
      description = "Lock the Sway session";
      partOf = [ "sway-session.target" ];
      serviceConfig = {
        # --daemonize returns only once the compositor has locked the session.
        Type = "forking";
        ExecStart = "${pkgs.swaylock}/bin/swaylock --daemonize --config /etc/framework/swaylock/config";
      };
    };

    framework-waybar = lib.mkIf prefs."appearance.bar" {
      description = "Framework desktop bar";
      wantedBy = [ "sway-session.target" ];
      partOf = [ "sway-session.target" ];
      path = [
        "/run/current-system/sw"
        pkgs.jq
        config.programs.sway.package
        pkgs.coreutils
      ];
      serviceConfig =
        let
          prepare = "${pkgs.runtimeShell} ${../config/sway/bar.sh}";
        in
        {
          ExecStartPre = prepare;
          ExecStart = "${pkgs.waybar}/bin/waybar -c %t/framework-waybar.json -s /etc/framework/waybar/style.css";
          ExecReload = [
            prepare
            "${pkgs.coreutils}/bin/kill -USR2 $MAINPID"
          ];
          Restart = "on-failure";
          RestartSec = 2;
        };
    };

    swayidle = {
      description = "Lock Sway on idle or before sleep";
      wantedBy = [ "sway-session.target" ];
      partOf = [ "sway-session.target" ];
      serviceConfig = {
        ExecCondition = swayRunning;
        ExecStart = "${pkgs.swayidle}/bin/swayidle -w timeout ${
          toString (prefs."desktop.lock" * 60)
        } '${lock}' before-sleep '${lock}'";
        Restart = "always";
        RestartSec = 2;
      };
    };

    wallpaper = {
      description = "Desktop wallpaper";
      wantedBy = [ "sway-session.target" ];
      partOf = [ "sway-session.target" ];
      path = [ pkgs.awww ];
      serviceConfig = {
        # A crashed compositor can leave sway-session.target active.
        ExecCondition = swayRunning;
        # awww-daemon signals READY=1 once its Wayland connection and socket exist.
        Type = "notify";
        ExecStart = "${pkgs.awww}/bin/awww-daemon --layer background --no-cache";
        ExecStartPost = applyWallpaper;
        ExecReload = applyWallpaper;
        TimeoutStartSec = 30;
        Restart = "on-failure";
        RestartSec = 2;
      };
    };
  };
}
