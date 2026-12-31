name:

{ lib, pkgs, ... }:

{
  services.hermes-agent.hermesHomeFiles =
    lib.mapAttrs' (
      file: _: lib.nameValuePair "profiles/${name}/${file}" (../../profiles + "/${name}/${file}")
    ) (builtins.readDir (../../profiles + "/${name}"))
    // {
      "profiles/${name}/config.yaml" = "${pkgs.runCommand "hermes-profile-${name}.yaml"
        { nativeBuildInputs = [ pkgs.yq-go ]; }
        ''
          yq '.skills.external_dirs = ["${../../skills}"]' \
            ${../../profiles + "/${name}/config.yaml"} > "$out"
        ''
      }";
    };
}
