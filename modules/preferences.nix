{
  lib,
  directory ? ../settings,
}:
let
  read =
    file:
    let
      name = file + ".json";
    in
    assert lib.assertMsg (
      (builtins.readDir directory).${name} or null == "regular"
    ) "Expected a regular settings file: ${name}";
    builtins.fromJSON (builtins.readFile (directory + "/${name}"));
  schema = read "schema";
  document = read "preferences";
  catalog = read "themes";
  local = value: builtins.match "local-[0-9a-f]{64}" value != null;
  valid =
    field: value:
    let
      kind = field.type;
    in
    if field.native or false then
      value == field.default
    else if kind == "boolean" then
      builtins.isBool value
    else if kind == "integer" || kind == "number" then
      (builtins.isInt value || (kind == "number" && builtins.isFloat value))
      && value >= field.min
      && value <= field.max
    else if kind == "binding" then
      builtins.isList value
      && builtins.length value <= 6
      && (!(field.required or false) || value != [ ])
      && lib.all builtins.isString value
    else
      builtins.isString value
      && (
        if kind == "choice" then
          builtins.elem value field.choices
        else if kind == "theme" then
          catalog ? ${value} || local value
        else if kind == "wallpaper" then
          value == "mars-express" || local value
        else
          kind == "text" && builtins.match field.pattern value != null
      );
  overrides = lib.mapAttrs (
    name: value:
    if document.version == 0 && lib.hasPrefix "keybindings." name && builtins.isString value then
      [ value ]
    else
      value
  ) document.values;
  prefs = lib.mapAttrs (name: field: overrides.${name} or field.default) schema.settings;
  invalid = lib.filterAttrs (name: value: !(valid schema.settings.${name} value)) prefs;
in
assert lib.assertMsg (
  schema.version == 1
  && builtins.elem document.version [
    0
    1
  ]
  &&
    builtins.attrNames document == [
      "values"
      "version"
    ]
) "Unsupported settings document";
assert lib.assertMsg (
  builtins.removeAttrs overrides (builtins.attrNames prefs) == { }
) "Unknown preferences";
assert lib.assertMsg (
  invalid == { }
) "Invalid settings: ${lib.concatStringsSep ", " (builtins.attrNames invalid)}";
{
  inherit prefs catalog schema;
}
