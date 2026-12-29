{
  prefs,
  lib,
  pkgs,
  config,
  updateJob,
  ...
}:
let
  channel = lib.removeSuffix "\n" (builtins.readFile ../nixpkgs-channel);
  # A candidate overrides only the subscription in its isolated evaluation.
  expected = lib.removePrefix "nixos-" (builtins.baseNameOf config.system.defaultChannel);
  # Git can be clean after a pull that changed deployed scripts or assets.
  # Only hash known source types. Never traverse settings/local or a home directory.
  sourceFiles =
    directory: pattern:
    map (path: lib.removePrefix (toString ../. + "/") (toString path)) (
      lib.filter (
        path: builtins.match pattern (baseNameOf path) != null && builtins.readFileType path == "regular"
      ) (lib.filesystem.listFilesRecursive directory)
    );
  inputs = [
    "configuration.nix"
    "hardware-configuration.nix"
    "settings/schema.json"
    "settings/themes.json"
  ]
  ++ sourceFiles ./. ".*[.]nix"
  ++ sourceFiles ../config "config|LICENSE|.*[.](bash|c|conf|css|json|kdl|lua|sh|svg|theme|toml|yml)"
  ++ sourceFiles ../migrations ".*[.]bash"
  ++ sourceFiles ../settings/palettes ".*[.]json"
  ++ sourceFiles ../tools/framework-settings ".*[.](py|css|tcss|png)";
  prepare = {
    Type = "oneshot";
    ExecStart = "${updateJob}/bin/framework-update";
    TimeoutStartSec = "2h";
    NoNewPrivileges = true;
    UMask = "0077";
    Nice = 10;
    LimitCORE = 0;
  };
  generations = pkgs.writeShellScriptBin "framework-generations" ''
    export PATH=${
      lib.makeBinPath [
        config.nix.package
        pkgs.coreutils
      ]
    }
    exec ${pkgs.python3}/bin/python -I ${../tools/framework-settings/framework_settings/generations.py} "$@"
  '';
in
{
  environment = {
    systemPackages = [ generations ];
    etc = {
      "framework/components.json".text = builtins.toJSON (
        {
          Kernel = config.boot.kernelPackages.kernel.version;
          Firefox = config.programs.firefox.package.version;
          Sway = pkgs.sway.version;
          Kitty = pkgs.kitty.version;
          Zellij = pkgs.zellij.version;
          Neovim = pkgs.neovim.version;
        }
        // lib.optionalAttrs prefs."development.rust" { Rust = pkgs.rustc.version; }
      );
      "framework/release".text = expected + "\n" + lib.version + "\n";
      "framework/esp".text = config.boot.loader.efi.efiSysMountPoint;
      "framework/update-inputs.json".text = builtins.toJSON (
        lib.genAttrs inputs (file: builtins.hashFile "sha256" (../. + "/${file}"))
      );
    };
  };
  systemd = {
    user = {
      services.framework-update = {
        description = "Prepare a reviewed Framework update without activation";
        serviceConfig = prepare;
      };
      services.framework-update-weekly = lib.mkIf prefs."system.autoPrepare" {
        description = "Check for a due Framework update on AC power";
        unitConfig.ConditionACPower = true;
        serviceConfig = prepare // {
          ExecStart = "${prepare.ExecStart} --scheduled";
        };
      };
      timers.framework-update-weekly = lib.mkIf prefs."system.autoPrepare" {
        partOf = [ "sway-session.target" ];
        wantedBy = [ "sway-session.target" ];
        # Retry a missed opportunity without waking a sleeping laptop.
        timerConfig = {
          OnActiveSec = "10min";
          OnCalendar = "*-*-* 00/6:00:00";
        };
      };
    };
    services.framework-retention = lib.mkIf prefs."system.retention" {
      description = "Retain verified system generations";
      before = [ "nix-gc.service" ];
      startAt = "weekly";
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${generations}/bin/framework-generations --weekly";
        UMask = "0077";
      };
    };
  };
  # Initial subscription on a fresh install. Existing channels stay user-managed.
  system.defaultChannel = channel;
  warnings =
    lib.optional (lib.version != expected)
      "Evaluating Nixpkgs ${lib.version}, expected ${expected}. Check nixpkgs-channel and the root channel.";

  nix.gc = {
    automatic = prefs."system.gc";
    dates = prefs."system.frequency";
  };
  nix.settings.auto-optimise-store = prefs."system.optimise";
}
