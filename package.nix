{
  buildPythonPackage,
  lib,
  pytestCheckHook,
}:

let
  manifest = lib.importJSON ./package.json;
in
buildPythonPackage {
  pname = "shikanime-skills";
  inherit (manifest) version;
  # The scripts are run by path, not imported, so there is no wheel to build.
  pyproject = false;

  src = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.unions [
      ./README.md
      ./package.json
      ./pyproject.toml
      ./skills
      ./skills.json
      ./tests
    ];
  };

  nativeCheckInputs = [ pytestCheckHook ];

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/share"
    cp -r skills "$out/share/skills"
    runHook postInstall
  '';

  meta = {
    description = "Agent skills for Hermes and compatible agents";
    homepage = "https://github.com/shikanime-labs/skills";
    license = lib.licenses.asl20;
  };
}
