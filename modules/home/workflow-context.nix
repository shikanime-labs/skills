{
  lib,
  ...
}:
let
  pluginDir = ../../plugins/workflow-context;
in
{
  services.hermes-agent.hermesHomeFiles = {
    "plugins/workflow-context/__init__.py" = "${pluginDir}/__init__.py";
    "plugins/workflow-context/plugin.yaml" = "${pluginDir}/plugin.yaml";
    "plugins/workflow-context/workflow-context.md" = "${pluginDir}/workflow-context.md";
  };

  services.hermes-agent.settings.context.engine = lib.mkDefault "workflow-context";
}
