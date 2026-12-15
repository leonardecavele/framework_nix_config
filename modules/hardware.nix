{ pkgs, ... }:
{
  services = {
    upower.enable = true;
    fwupd.enable = true;
  };
  #Only refresh firmware metadata on request.
  systemd.timers.fwupd-refresh.enable = false;
  environment.systemPackages = with pkgs; [
    kanshi
    upower
  ];
  systemd.user = {
    timers.framework-battery = {
      wantedBy = [ "sway-session.target" ];
      partOf = [ "sway-session.target" ];
      timerConfig = {
        OnActiveSec = "30s";
        OnUnitActiveSec = "1min";
        AccuracySec = "10s";
      };
    };
    services = {
      framework-battery = {
        unitConfig.ConditionPathExistsGlob = "/sys/class/power_supply/*/capacity";
        partOf = [ "sway-session.target" ];
        serviceConfig = {
          Type = "oneshot";
          ExecStart = "/run/current-system/sw/bin/framework-settings --battery-check";
        };
      };
      kanshi = {
        description = "Apply confirmed display layouts in Sway";
        wantedBy = [ "sway-session.target" ];
        partOf = [ "sway-session.target" ];
        unitConfig.ConditionPathExists = "%S/framework/kanshi.conf";
        serviceConfig = {
          ExecStart = "${pkgs.kanshi}/bin/kanshi -c %S/framework/kanshi.conf";
          Restart = "on-failure";
          RestartSec = 3;
        };
      };
    };
  };
}
