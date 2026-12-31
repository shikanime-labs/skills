name:

{
  config,
  lib,
  pkgs,
  ...
}:

let
  cfg = config.programs.hermes-profiles.${name};
  defaults = lib.importJSON (
    pkgs.runCommand "hermes-profile-${name}.json" { nativeBuildInputs = [ pkgs.yq-go ]; } ''
      yq -o=json ${source}/config.yaml > "$out"
    ''
  );
  json = pkgs.formats.json { };
  source = ../../profiles + "/${name}";
in
{
  config = {
    programs.hermes-profiles.${name}.settings = lib.mkMerge [
      (lib.mapAttrsRecursive (_: lib.mkDefault) defaults)
      { skills.external_dirs = [ ../../skills ]; }
    ];
    services.hermes-agent.hermesHomeFiles = lib.mapAttrs' (
      file: _:
      lib.nameValuePair "profiles/${name}/${file}" (
        if file == "config.yaml" then
          "${json.generate "hermes-profile-${name}-config.json" cfg.settings}"
        else
          source + "/${file}"
      )
    ) (builtins.readDir source);
  };
  options.programs.hermes-profiles.${name}.settings = lib.mkOption {
    inherit (json) type;
    default = { };
    description = "Settings of the ${name} profile, on top of its config.yaml.";
  };
}
