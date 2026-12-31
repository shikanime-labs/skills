name:

{
  config,
  lib,
  pkgs,
  ...
}:

let
  cfg = config.programs.hermes-profiles.${name};
  json = pkgs.formats.json { };
  settings = pkgs.runCommand "hermes-profile-${name}" { } ''
    ${lib.getExe (pkgs.callPackage ../../pkgs/hermes-profile-config { })} \
      ${source}/config.yaml ${json.generate "settings.json" cfg.settings} > "$out"
  '';
  source = ../../profiles + "/${name}";
in
{
  config = {
    programs.hermes-profiles.${name}.settings.skills.external_dirs = [ ../../skills ];
    services.hermes-agent.hermesHomeFiles = lib.mapAttrs' (
      file: _:
      lib.nameValuePair "profiles/${name}/${file}" (
        if file == "config.yaml" then "${settings}" else source + "/${file}"
      )
    ) (builtins.readDir source);
  };
  options.programs.hermes-profiles.${name}.settings = lib.mkOption {
    inherit (json) type;
    default = { };
    description = "Settings merged over the config.yaml of the ${name} profile.";
  };
}
