{
  prefs,
  lib,
  pkgs,
  config,
  ...
}:
let
  channel = lib.removeSuffix "\n" (builtins.readFile ../nixpkgs-channel);
  expected = lib.removePrefix "nixos-" (builtins.baseNameOf channel);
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
  environment.systemPackages = [ generations ];
  environment.etc."framework/release".text = expected + "\n" + lib.version + "\n";
  systemd.services.framework-retention = lib.mkIf prefs."system.retention" {
    description = "Retain verified system generations";
    before = [ "nix-gc.service" ];
    startAt = "weekly";
    serviceConfig = {
      Type = "oneshot";
      ExecStart = "${generations}/bin/framework-generations --weekly";
      UMask = "0077";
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
