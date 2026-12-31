{ lib }:

{
  # Home Manager module that installs the Hermes profile in `src`.
  mkProfile =
    {
      name,
      skills ? ../../skills,
      src,
    }:
    { pkgs, ... }: {
      services.hermes-agent.hermesHomeFiles =
        lib.mapAttrs' (file: _: lib.nameValuePair "profiles/${name}/${file}" (src + "/${file}")) (
          builtins.readDir src
        )
        // {
          "profiles/${name}/config.yaml" = "${pkgs.runCommand "hermes-profile-${name}.yaml"
            { nativeBuildInputs = [ pkgs.yq-go ]; }
            ''
              yq '.skills.external_dirs = ["${skills}"]' ${src + "/config.yaml"} > "$out"
            ''
          }";
        };
    };
}
