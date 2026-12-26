# Hermes Plugins (sks-selfupdate Companion)

Each Hermes home manages its own plugin code; Nix and the container image
ship none. Read this when `SKILL.md` step 5 reaches a Hermes agent, or when
a fresh host or pod has no plugins yet.

## What to install

| Home | Plugins |
| --- | --- |
| main agent | `hermes-lcm`, `hermes-memory-wiki`, `hermes-mobile-app-connector`, `honcho`, ponytail |
| `coder` | `honcho` |
| `designer` | `hermes-lcm`, `honcho`, ponytail |
| `reviewer` | `honcho` |

`plugins.enabled` in each home's `config.yaml` is the source of truth. When
it names a plugin this table lacks, install that one too and fix the table.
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

## ponytail

The curated catalog has no ponytail and `hermes plugins install` refuses its
manifest. Clone the reviewed revision instead, never a branch:

```bash
dir="$HERMES_HOME/plugins/ponytail"
rev=2ed6c52c9d7e5e56942508591085fd45dea277d3
[ -d "$dir/.git" ] || git clone https://github.com/DietrichGebert/ponytail "$dir"
git -C "$dir" cat-file -e "$rev" || git -C "$dir" fetch origin "$rev"
git -C "$dir" checkout --detach "$rev"
```

Move the revision only through a reviewed change to this file. The `designer`
clone goes to `$HERMES_HOME/profiles/designer/plugins/ponytail`, where
`$HERMES_HOME` is the main home.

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
- **A distribution cannot grant plugin permissions.** Hermes drops
  `allow_tool_override` and capability grants from a distributed
  `config.yaml`. No plugin above needs one; a grant is the operator's call.
