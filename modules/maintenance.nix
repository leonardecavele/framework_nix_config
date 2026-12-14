{ prefs, lib, ... }:
let
  channel = lib.removeSuffix "\n" (builtins.readFile ../nixpkgs-channel);
  expected = lib.removePrefix "nixos-" (builtins.baseNameOf channel);
in
{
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
