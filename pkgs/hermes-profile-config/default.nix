{ lib, rustPlatform }:

rustPlatform.buildRustPackage {
  cargoLock.lockFile = ./Cargo.lock;
  meta = {
    description = "Applies settings over the config.yaml of a Hermes profile";
    license = lib.licenses.asl20;
    mainProgram = "hermes-profile-config";
  };
  pname = "hermes-profile-config";
  src = lib.fileset.toSource {
    fileset = lib.fileset.unions [
      ./Cargo.lock
      ./Cargo.toml
      ./src
    ];
    root = ./.;
  };
  version = "0.1.0";
}
