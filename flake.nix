{
  description = "Agent skills for Hermes and compatible agents";
  inputs = {
    devenv = {
      inputs = {
        flake-parts.follows = "flake-parts";
        git-hooks.follows = "git-hooks";
        nixpkgs.follows = "nixpkgs";
      };
      url = "github:cachix/devenv";
    };
    devlib = {
      inputs = {
        devenv.follows = "devenv";
        flake-parts.follows = "flake-parts";
        git-hooks.follows = "git-hooks";
        nixpkgs.follows = "nixpkgs";
        treefmt-nix.follows = "treefmt-nix";
      };
      url = "github:shikanime-labs/devlib";
    };
    flake-parts = {
      inputs.nixpkgs-lib.follows = "nixpkgs";
      url = "github:hercules-ci/flake-parts";
    };
    git-hooks = {
      inputs.nixpkgs.follows = "nixpkgs";
      url = "github:cachix/git-hooks.nix";
    };
    nixpkgs.url = "github:nixos/nixpkgs/nixpkgs-unstable";
    treefmt-nix = {
      inputs.nixpkgs.follows = "nixpkgs";
      url = "github:numtide/treefmt-nix";
    };
  };
  nixConfig = {
    extra-substituters = [
      "https://cachix.cachix.org"
      "https://devenv.cachix.org"
      "https://shikanime.cachix.org"
      "https://shikanime-labs.cachix.org"
      "https://shikanime-studio.cachix.org"
    ];
    extra-trusted-public-keys = [
      "cachix.cachix.org-1:eWNHQldwUO7G2VkjpnjDbWwy4KQ/HNxht7H4SSoMckM="
      "devenv.cachix.org-1:w1cLUi8dv3hnoSPGAuibQv+f9TZLr6cv/Hm9XgU50cw="
      "shikanime.cachix.org-1:OrpjVTH6RzYf2R97IqcTWdLRejF6+XbpFNNZJxKG8Ts="
      "shikanime-labs.cachix.org-1:ZaVsINKHNJYGzOvNLqwQn3siqkGiFmHyZB5ywqUqpcU="
      "shikanime-studio.cachix.org-1:KxV6aDFU81wzoR9u6pF1uq0dQbUuKbodOSP8/EJHXO0="
    ];
  };
  outputs =
    inputs@{
      devenv,
      devlib,
      flake-parts,
      git-hooks,
      treefmt-nix,
      ...
    }:
    flake-parts.lib.mkFlake { inherit inputs; } {
      imports = [
        ./modules/flake/home.nix
        devenv.flakeModule
        devlib.flakeModule
        git-hooks.flakeModule
        treefmt-nix.flakeModule
      ];
      perSystem = { config, pkgs, ... }: {
        checks = {
          inherit (config.packages) hermes-profile-config;
          default = config.packages.default;
          ty =
            pkgs.runCommand "ty-check"
              {
                nativeBuildInputs = [ pkgs.ty ];
                src = ./.;
              }
              ''
                cp -r "$src" src
                chmod -R u+w src
                cd src
                ty check --python "${pkgs.python312.withPackages (ps: [ ps.pytest ])}/bin/python"
                touch "$out"
              '';
        };
        devenv.shells.default.imports = [
          devlib.devenvModules.git
          devlib.devenvModules.nix
          devlib.devenvModules.python
          devlib.devenvModules.shell
        ];
        packages = {
          default = pkgs.python3Packages.buildPythonPackage {
            installPhase = ''
              runHook preInstall
              mkdir -p "$out/share"
              cp -r skills "$out/share/skills"
              runHook postInstall
            '';
            nativeCheckInputs = [ pkgs.python3Packages.pytestCheckHook ];
            pname = "shikanime-skills";
            pyproject = false;
            src = ./.;
            version = "2.1.0";
          };
          hermes-profile-config = pkgs.callPackage ./pkgs/hermes-profile-config { };
        };
      };
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "aarch64-darwin"
      ];
    };
}
