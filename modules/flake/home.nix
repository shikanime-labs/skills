{ lib, ... }:

{
  flake.homeModules = {
    default = import ../home/default.nix;
    skills = import ../home/default.nix;
  }
  // lib.genAttrs' [ "coder" "designer" "orchestrator" "reviewer" ] (
    name: lib.nameValuePair "${name}-profile" (import ../home/profile.nix name)
  );
}
