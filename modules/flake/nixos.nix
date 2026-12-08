{
  flake = {
    nixosModules = {
      default = import ../nixos/default.nix;
      skills = import ../nixos/default.nix;
      workflow-context = import ../nixos/workflow-context.nix;
    };
  };
}
