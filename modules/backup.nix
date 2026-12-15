{ pkgs, backupJob, ... }:
{
  environment.systemPackages = with pkgs; [
    restic
    rclone
  ];
  systemd.user.timers.framework-backup = {
    description = "Check for overdue encrypted backups during Sway sessions";
    partOf = [ "sway-session.target" ];
    wantedBy = [ "sway-session.target" ];
    timerConfig = {
      OnActiveSec = "3min";
      OnUnitActiveSec = "6h";
    };
  };
  systemd.user.services.framework-backup = {
    description = "Back up only when due and on the trusted LAN";
    partOf = [ "sway-session.target" ];
    serviceConfig = {
      Type = "oneshot";
      ExecStart = "${backupJob}/bin/framework-backup";
      TimeoutStartSec = "130min";
      UMask = "0077";
      Nice = 10;
      LimitCORE = 0;
    };
  };
}
