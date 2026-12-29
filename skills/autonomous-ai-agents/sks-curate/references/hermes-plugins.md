# Hermes Plugins (Whole-Catalog Pass Companion)

Each Hermes home manages its own plugin code, except for the plugins that Nix
and the container image ship. Read this when `whole-catalog.md` step 5 reaches
a Hermes agent, or when a fresh host or pod has no plugins yet.

## What to install

Every home, the main agent's and each profile's, needs `honcho`. The profiles
also enable:

| Profile | Plugins | Toolset |
| --- | --- | --- |
| `coder` | `proof-finder`, `rea` | `proof_finder` |
| `designer` | `obsidian` | none |
| `orchestrator` | `advanced-delegation` | none |
| `reviewer` | `hermes-security` | `security` |

Some hosts already carry plugins, for the main agent and every profile. Never
install these there, because an installed copy replaces the patched one:

- **Nix hosts:** `advanced-delegation`, `google`, `hermes-security`,
  `memory-wiki`, `obsidian`, `proof-finder` and `rea`.
- **The cluster image:** the same, plus `google-meet`,
  `hermes-mobile-app-connector` and `mcp-serve`.

They are patched because Hermes's Nix build reports version `0.0.0` and refuses
most of them from the catalog. Every other host installs what its homes enable.
The catalog calls `memory-wiki` `hermes-memory-wiki`.

`plugins.enabled` in each home's `config.yaml` is the source of truth. When
it names another plugin, install that one too and add it here.
Bundled plugins (`disk-cleanup`, `security-guidance`,
`platforms/a2a-platform`) need no install.

## Catalog plugins

```bash
hermes plugins install honcho --no-enable --yes-deps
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

- **`agent.coding_context: focus` hides plugin toolsets.** In a repository it
  leaves only the coding tools and the MCP servers. Use `auto` in a profile
  that needs a plugin's toolset.
- **honcho needs the `honcho-ai` package.** The image and the hosts ship it
  with Hermes. When the install reports it missing, fix the package in
  `machines`; never install it into the agent's home.
- **"needs Hermes >=X; this is 0.0.0".** The Nix build does not know its
  version. Do not work around it on the host: add the plugin to `machines`,
  which carries the patched copies.
- **A distribution cannot grant plugin permissions.** Hermes drops
  `allow_tool_override` and capability grants from a distributed
  `config.yaml`. `honcho` doesn't need one; a grant is the operator's call.
