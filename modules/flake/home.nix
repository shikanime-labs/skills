{ lib, ... }:

let
  skillsLib = import ../lib { inherit lib; };
in
{
  flake = {
    homeModules = {
      coder-profile = skillsLib.mkProfile {
        name = "coder";
        src = ../../profiles/coder;
      };
      default = import ../home/default.nix;
      designer-profile = skillsLib.mkProfile {
        name = "designer";
        src = ../../profiles/designer;
      };
      orchestrator-profile = skillsLib.mkProfile {
        name = "orchestrator";
        src = ../../profiles/orchestrator;
      };
      reviewer-profile = skillsLib.mkProfile {
        name = "reviewer";
        src = ../../profiles/reviewer;
      };
      skills = import ../home/default.nix;
    };
    lib = skillsLib;
  };
}
