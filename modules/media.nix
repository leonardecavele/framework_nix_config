{ pkgs, ... }:
let
  clipboard = pkgs.writeShellApplication {
    name = "framework-clipboard";
    runtimeInputs = with pkgs; [
      wl-clipboard
      cliphist
      wofi
      file
    ];
    text = ''
      umask 077
      history_tool() {
        cliphist -config-path /dev/null -db-path "$XDG_RUNTIME_DIR/framework-clipboard.db" -max-items 100 "$@"
      }
      case "$1" in
        store)
          case "''${CLIPBOARD_STATE:-data}" in
            data) history_tool store ;;
          esac
          ;;
        pick|delete)
          item=$(history_tool list | wofi --dmenu --cache-file /dev/null --prompt "$1 clipboard" ) || exit 0
          [[ "$item" =~ ^[0-9]+[[:space:]] ]] || exit 0
          if [[ "$1" == delete ]]; then
            history_tool delete <<<"$item"
          else
            mime=$(history_tool decode <<<"$item" | file --mime-type -b -)
            [[ $mime == image/* ]] || mime='text/plain;charset=utf-8'
            history_tool decode <<<"$item" | wl-copy --type "$mime"
          fi
          ;;
        wipe) history_tool wipe ;;
        *) exit 2 ;;
      esac
    '';
  };
  record = pkgs.writeShellApplication {
    name = "record-screen";
    runtimeInputs = with pkgs; [
      wf-recorder
      sway
      jq
      libnotify
    ];
    text = ''
      umask 077
      mkdir -p "$HOME/Videos/Recordings"
      target="$HOME/Videos/Recordings/$(date +%F-%H%M%S-%N).mkv"
      output=$(swaymsg -rt get_outputs | jq -er '.[] | select(.active and .focused) | .name')
      notify-send "Recording $output without audio" "$target" || true
      exec wf-recorder -o "$output" -f "$target"
    '';
  };
in
{
  environment.systemPackages = [
    clipboard
    (pkgs.writeShellApplication {
      name = "framework-annotate";
      runtimeInputs = with pkgs; [
        slurp
        grim
        swappy
      ];
      text = ''
        area=$(slurp) || exit 0
        grim -g "$area" - | swappy -f -
      '';
    })
  ];
  systemd.user.services = {
    framework-clipboard = {
      description = "Sway clipboard history in the runtime directory";
      wantedBy = [ "sway-session.target" ];
      partOf = [ "sway-session.target" ];
      serviceConfig = {
        ExecStart = "${pkgs.wl-clipboard}/bin/wl-paste --watch ${clipboard}/bin/framework-clipboard store";
        ExecStopPost = "-${clipboard}/bin/framework-clipboard wipe";
        Restart = "on-failure";
        RestartSec = 3;
      };
    };
    framework-record = {
      description = "User-requested screen recording";
      partOf = [ "sway-session.target" ];
      serviceConfig = {
        ExecStart = "${record}/bin/record-screen";
        KillSignal = "SIGINT";
        TimeoutStopSec = 25;
      };
    };
  };
}
