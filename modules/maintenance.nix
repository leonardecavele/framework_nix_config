{ lib, ... }:
{
  # Initial subscription on a fresh install. Existing channels stay user-managed.
  system.defaultChannel = lib.removeSuffix "\n" (builtins.readFile ../nixpkgs-channel);

  nix.gc = {
    automatic = true;
    dates = "weekly";
  };
  nix.settings.auto-optimise-store = true;
}
