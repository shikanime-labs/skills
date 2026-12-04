---
name: hermes-agent-overrides
description: "Runtime fixes for Hermes Agent on the automata fleet host."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - hermes
      - automata
      - troubleshooting
platforms:
  - linux
---

# hermes-agent runtime fixes (automata)

Runtime fixes for Hermes Agent as deployed on the automata fleet host:
symptom, cause, and fix for issues hit in production. The `hermes-agent`
skill itself ships with the agent runtime, not this catalog; these notes
complement it.

## "Memory provider 'X' is not installed" warning

The warning fires when `memory.provider` names a plugin that fails to
*load* — `hermes plugins list` showing it "enabled" only reflects the
config enable-list, never importability. Hermes auto-installs on miss and
caches the failure ("its automatic install failed recently"), so the
warning repeats until the dependency is fixed.

Diagnose in this order:

1. Confirm the provider name in config (`memory.provider`) and the plugin's
   enable state via `hermes plugins list`.
2. Read the plugin's declared Python dependencies and required configuration
   keys from its `plugin.yaml` and from the disclosure text printed by `hermes
   plugins install <name>`; confirm each requirement is satisfied in the hermes
   setup.
3. Test importability directly: `HERMES_PYTHON` is exported by the `hermes`
   launcher wrapper (`head -20 $(readlink -f $(which hermes))`) — use it to
   import the plugin's declared dependency packages and the plugin package
   itself. A missing pip dependency in the hermes env is the usual root cause.
4. Prove a regression: old stack traces in `~/.hermes/logs/` naming a
   `/nix/store/...-python3.14-<dep>-x.y.z` path show the dependency existed in a
   previous build, i.e. a rebuild dropped it.

Fix paths:

- **Regular installs:** `hermes plugins install <name> --yes-deps --enable` —
  bare non-interactive installs always refuse with "dependency install skipped
  (non-interactive)"; `--yes-deps` answers the consent prompt.
- **Nix-managed installs (automata):** the same command refuses by design — "the
  Nix package's dependency environment lacks <dep> — add them to the Nix package
  (`extraPythonPackages` for plugin requirements, `extraDependencyGroups` for
  Hermes extras) and rebuild". Nothing can be pip-installed into the read-only
  store env; the fix lands in the machines flake / image rebuild
  (`automata-image-chain`), never in the guest. After rebuilds, verify
  `~/.hermes/plugins/nix-managed-*` symlinks still point at built python
  packages (with `lib/python*/site-packages`) — a switch to a bare source copy
  silently drops pip deps.

## The machines wrapper swallows module `extraPythonPackages`

The upstream module builds the service package as `cfg.package.override {
extraPythonPackages = ...; extraDependencyGroups = ...; }` and `cfg.package` is
machines' shared wrapper (`pkgs/hermes-agent/default.nix`). The wrapper collects
unknown args into `...`, so the override re-calls the wrapper, the extras are
dropped, and the sealed venv silently loses the deps — green eval, green build,
dead plugin. Swallow test: `.override { extraPythonPackages = [ x ]; }` on the
wrapper returns the SAME drvPath as the wrapper.

Fix shape (user preference — shared placement, no arg plumbing): do NOT
declare-and-forward the args through the wrapper; bake the package into the
wrapper itself — `honchoAi = hermes-agent.python.pkgs.callPackage ../honcho-ai {
};` then `(hermes-agent.override { extraPythonPackages = [ honchoAi ];
}).overrideAttrs (...)`. There is NO package-level `extraPlugins` override
upstream — `extraPlugins` is a MODULE option only (upstream nix/moduleCommon.nix
symlinks plugins into `${hermesHome}/plugins/nix-managed-*`, same discovery as
the bundled root). Final placement: plugin packages are flake outputs
`packages.${system}.hermes-plugin-*` (constructed in
`modules/flake/packages.nix` alongside the single `hermes-agent` wrapper
construction); `mkHermesAgentModule` (nixos, 7 plugins) and
`mkHermesAgentHomeModule` (hm via `home-manager.sharedModules`, 4) each set a
fused sorted `services.hermes-agent = { extraPlugins; package; };` record (hm
defaults `services.hermes-agent.package` to the upstream BASE package, so it
must be pinned explicitly). Do NOT put plugin lists in package passthru — user
rejected it: plugin wiring is module-only. Profiles keep ZERO plugin/honcho
wiring. Refactor proof: eval before/after and assert drvPaths byte-identical
(automata image, kushira toplevel, fushi hm package).

Facts that matter:

- The base package always ships the `all` dependency group (`dependency-groups =
  [ "all" ] ++ groups`), so most `extraDependencyGroups` entries are redundant;
  only `extraPythonPackages` (lock-bypass packages) actually changes the venv.
- The base package exposes `.python` (the lock-selected interpreter); build venv
  additions via `<pkg>.python.pkgs.callPackage`, never a plain nixpkgs python
  attr.
- Prove extras wiring without building: the drv-chain trace in
  `automata-image-chain` (image drv → … → `unit-hermes-agent.service.drv` →
  package drv → `hermes-agent-env.drv`); the runtime venv must carry the dep and
  the core venv must stay clean.

## Testing hermes-agent changes on automata (no root)

Automata sessions run under `no_new_privileges` — sudo is impossible, so
`nixos-rebuild switch` is out; the deploy path is the containerdisk image
rebuild anyway (`automata-image-chain`). The full test is build + runtime
probe, all rootless:

1. `nixos-rebuild build --flake '<flake>#<host>'` builds any workstation
   toplevel without root. automata itself is NOT a `nixosConfiguration` — its
   deliverable is `packages.${system}.automata-oci-image`; `nix build` that
   instead.

2. `nix build '<flake>#packages.<system>.hermes-agent'` → the new package. Its
   sealed venv python is the `HERMES_PYTHON=` export inside `<pkg>/bin/hermes`
   (`grep HERMES_PYTHON <pkg>/bin/hermes`) — a separate `…-hermes-agent-env`
   store path; probe deps with that python directly.

3. Prove the plugin loads the way hermes does — standalone importlib load of the
   plugin dir, which exercises all its top-level deps:

   ```python
   spec = importlib.util.spec_from_file_location(
       'plugin_pkg', f'{D}/__init__.py', submodule_search_locations=[D])
   m = importlib.util.module_from_spec(spec); sys.modules['plugin_pkg'] = m; spec.loader.exec_module(m)
   ```

   Without `submodule_search_locations` the plugin's relative imports (`from
   .client import …`) fail with a misleading `No module named 'plugin_pkg'`.

4. Check the pip name vs import name before probing (`honcho-ai` imports as
   `honcho`) — a failed import probe may be a typo, not a missing dep.

Pitfalls:

- `hermes plugins list` can hang unattended (minutes) — never gate verification
  on it; the importlib probe is the ground truth.
- The running service's env is readable via `/proc/<pid>/environ` (same user) —
  the way to check which secrets the unit actually injects.
- The honcho plugin resolves its key as honcho.json host-block `apiKey` → raw
  `apiKey` → `HONCHO_API_KEY` secret → `""`; a keyless tailnet server still
  works, so a missing key is not automatically a failure.
