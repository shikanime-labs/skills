# Hermes Plugins (Whole-Catalog Pass Companion)

Each Hermes home manages its own plugin code; Nix and the container image
ship none. Read this when `whole-catalog.md` step 5 reaches a Hermes agent, or when
a fresh host or pod has no plugins yet.

## What to install

Every home, the main agent's and each profile's, needs `honcho`. The main
home also needs `obsidian`.

On the cluster, install only `honcho`. The image carries `obsidian` and these
plugins, patched because Hermes's Nix build reports version `0.0.0` and refuses
them from the catalog: `advanced-delegation`, `google`, `google-meet`,
`hermes-mobile-app-connector`, `hermes-security`, `mcp-serve`, `memory-wiki`,
`proof-finder` and `rea`. An installed copy replaces the patched one.

`plugins.enabled` in each home's `config.yaml` is the source of truth. When
it names another plugin, install that one too and add it here.
Bundled plugins (`disk-cleanup`, `security-guidance`,
`platforms/a2a-platform`) need no install.

## Catalog plugins

```bash
hermes plugins install honcho --no-enable --yes-deps
hermes plugins install obsidian --no-enable --yes-deps
hermes -p coder plugins install honcho --no-enable --yes-deps
hermes plugins update --yes      # every plugin of the main home
hermes -p coder plugins update --yes
```

- `-p <profile>` targets a profile's own plugin directory. A plugin in the
  main home is not visible to the profiles, so install and update in each.
- Without `--yes`, an update refuses to run when no terminal is attached.
- `--no-enable` is required where `HERMES_MANAGED` is set: the main
  `config.yaml` is read-only there and already lists the enabled plugins.

## Leftovers from Nix

Homes that Nix managed can hold `nix-managed-*` links in `plugins/`. List
them, and remove only the ones whose target no longer exists:

```bash
find "$HERMES_HOME/plugins" -maxdepth 1 -name 'nix-managed-*' -xtype l
```

## Verify

Restart the gateway, then run `hermes plugins list` in every home: each
enabled plugin is installed. A missing memory provider only logs a warning
and a missing context engine falls back to the built-in one, so a running
gateway proves nothing about plugins.

## Pitfalls

- **honcho needs the `honcho-ai` package.** The image and the hosts ship it
  with Hermes. When the install reports it missing, fix the package in
  `machines`; never install it into the agent's home.
- **"needs Hermes >=X; this is 0.0.0".** The Nix build does not know its
  version. Do not work around it on the host: `machines` carries patched copies
  for the image only.
- **A distribution cannot grant plugin permissions.** Hermes drops
  `allow_tool_override` and capability grants from a distributed
  `config.yaml`. `honcho` doesn't need one; a grant is the operator's call.
