name:

{
  config,
  lib,
  pkgs,
  ...
}:

let
  cfg = config.services.hermes-agent;
  merge = pkgs.writeShellApplication {
    excludeShellChecks = [ "SC2016" ];
    name = "hermes-profile-merge";
    runtimeInputs = [ pkgs.yq-go ];
    text = ''
      umask 077
      existing=/dev/null
      if [ -s "$2" ]; then existing=$2; fi
      yq eval-all '. as $file ireduce ({}; . * $file) | .skills.external_dirs = ["${../../skills}"]' \
        "$existing" "$1" > "$2.tmp"
      mv "$2.tmp" "$2"
    '';
  };
  source = ../../profiles + "/${name}";
in
{
  home.activation = lib.mkIf cfg.enable {
    "hermesProfile-${name}" = lib.hm.dag.entryAfter [ "hermesAgentSetup" ] ''
      run ${lib.getExe merge} ${source}/config.yaml ${lib.escapeShellArg "${cfg.hermesHome}/profiles/${name}/config.yaml"}
    '';
  };
  services.hermes-agent.hermesHomeFiles = lib.mapAttrs' (
    file: _: lib.nameValuePair "profiles/${name}/${file}" (source + "/${file}")
  ) (removeAttrs (builtins.readDir source) [ "config.yaml" ]);
}
