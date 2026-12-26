{
  services.hermes-agent.settings.skills = {
    auto_load = [
      "sks-commit"
      "sks-pr"
    ];
    external_dirs = [ ../../skills ];
  };
}
