{ lib, ... }:

{
  flake.homeModules = {
    default = import ../home/default.nix;
    skills = import ../home/default.nix;
  }
  // lib.genAttrs [ "coder" "designer" "orchestrator" "reviewer" ] (import ../home/profile.nix);
}
