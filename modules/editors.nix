{
  pkgs,
  lib,
  prefs,
  ...
}:
let
  #The Marketplace archive contains one IdeaVIM directory with lib/ below it.
  archive = pkgs.fetchurl {
    url = "https://plugins.jetbrains.com/files/164/1225302/IdeaVIM-2.49.1.zip";
    sha256 = "6ee8fa5f95461822686b7c281502b9f4c6acf02f5f95d3973fa483ac6924cbc1";
  };
  ideaVim = pkgs.runCommand "IdeaVIM-2.49.1" { nativeBuildInputs = [ pkgs.unzip ]; } ''
    unzip -q ${archive}
    test -f IdeaVIM/lib/IdeaVIM-2.49.1.jar
    mv IdeaVIM "$out"
  '';
  ides = {
    clion = pkgs.clion;
    pycharm = pkgs.pycharm;
    rustrover = pkgs.rust-rover;
    goland = pkgs.goland;
    webstorm = pkgs.webstorm;
  };
  enabled = lib.attrValues (lib.filterAttrs (id: _: prefs."editors.${id}") ides);
  allowed = [
    "discord"
    "discord-unwrapped"
  ]
  ++ lib.concatMap (ide: [
    ide.pname
    "${ide.pname}-with-plugins"
  ]) enabled;
in
{
  nixpkgs.config.allowUnfreePredicate = pkg: builtins.elem (lib.getName pkg) allowed;
  environment.systemPackages = map (ide: pkgs.jetbrains.plugins.addPlugins ide [ ideaVim ]) enabled;
}
