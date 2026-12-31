name:

{ lib, pkgs, ... }:

let
  source = ../../profiles + "/${name}";
  config = pkgs.runCommand "hermes-profile-${name}.yaml" { nativeBuildInputs = [ pkgs.yq-go ]; } ''
    skills=${../../skills} yq '.skills.external_dirs = [strenv(skills)]' ${source}/config.yaml > $out
  '';
in
{
  services.hermes-agent.hermesHomeFiles = lib.mapAttrs' (
    file: _:
    lib.nameValuePair "profiles/${name}/${file}" (
      if file == "config.yaml" then "${config}" else source + "/${file}"
    )
  ) (builtins.readDir source);
}
