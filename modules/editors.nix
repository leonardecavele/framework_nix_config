{
  pkgs,
  lib,
  prefs,
  editorInit,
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
    inherit (pkgs)
      clion
      pycharm
      goland
      webstorm
      ;
    rustrover = pkgs.rust-rover;
  };
  enabled = lib.attrValues (lib.filterAttrs (id: _: prefs."editors.${id}") ides);
  packages = builtins.listToAttrs (
    map (ide: lib.nameValuePair ide.pname (pkgs.jetbrains.plugins.addPlugins ide [ ideaVim ])) enabled
  );
  #Both upstream desktop entries and Super+P launch the executable by name.
  launcher =
    name: package:
    lib.hiPrio (
      pkgs.writeShellScriptBin name ''
        ${editorInit}/bin/framework-editor-defaults ${name} || echo "Editor defaults unavailable" >&2
        exec ${package}/bin/${name} "$@"
      ''
    );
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
  environment.etc."framework/editors.json".text = builtins.toJSON (
    lib.mapAttrs (_: toString) packages
  );
  environment.systemPackages =
    lib.attrValues packages
    ++ lib.optionals prefs."editors.alwaysLight" (lib.mapAttrsToList launcher packages);
}
