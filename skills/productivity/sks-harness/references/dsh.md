# dsh reference (DeepSeek harness)

Read this file when running under dsh, the DeepSeek harness (cordis-based,
"everything is a plugin"), whose home is `~/.dsh/`. Sections are tagged with the
primitive surfaces of `references/harness.md`. Grounding, read 2026-12-18
against the running install (`@deepseek-ai/dsh` 0.3.0-rc.4, desktop profile):
the shipped package manifest, the shipped scheduler guide, and the public CLI
guide are tagged "docs"; the session tool surface and the local home layout are
tagged "observed". The ledger, board, delegation, and scheduler sections each
locate the skill that carries that detail.

## (a) Skill discovery and loading

- A session loads a skill through the harness `skill` tool by exact
  name (observed). A skill is a directory holding a `SKILL.md` with
  YAML frontmatter; `name` equals the directory and the
  `description` carries the trigger.
- Personal skills live in `~/.dsh/skills/<name>/` (observed: the
  `caveman`/`ponytail` families, `cavecrew`, `megacave`,
  `ultracave`, `github`). Docs: skills also load from
  `.agents/skills/` — observed here as `~/.agents/skills/` holding
  62 skills, including the whole `sks-*` catalog this file ships in.

### Resync this catalog

Install and resync routes for this catalog into a dsh home; both
discovery paths above accept a plain directory copy:

1. Copy each skill directory from a clone of this repo into
   `~/.dsh/skills/` and/or `~/.agents/skills/` — the observed
   personal skills live in `~/.dsh/skills/`, while the `sks-*`
   catalog currently loads from `~/.agents/skills/`.

From a clone of this repo:

```bash
# copy every skill into a dsh skill discovery directory
mkdir -p ~/.dsh/skills ~/.agents/skills
for d in skills/*/*/; do cp -R "$d" ~/.dsh/skills/; done
for d in skills/*/*/; do cp -R "$d" ~/.agents/skills/; done
```

The copy overwrites same-named installed skills; the clone is the source
of truth.

#### Resync after pulling main

```bash
cd /clone && git pull --ff-only
mkdir -p ~/.dsh/skills ~/.agents/skills
for d in skills/*/*/; do cp -R "$d" ~/.dsh/skills/; done
for d in skills/*/*/; do cp -R "$d" ~/.agents/skills/; done
```

#### Verify the load

- The skill resolves through the `skill` tool by exact name in a
  fresh session.
- The frontmatter `name` equals the directory.

## (b) Execution ledger

Carried in `sks-task` `references/dsh.md`.

## (c) Work board

Carried in `sks-task` `references/dsh.md`.

## (d) Delegation and fan-out

Carried in `sks-task` `references/fan-out.md`.

## (e) Scheduling

Carried in `sks-schedule` `references/dsh.md`.

## (f) CLI and config surface

- CLI (docs): `npx @deepseek-ai/dsh` — the manifest pins engines
  `node ^24.22.3 || >=26.13.1` at 0.3.0-rc.4 and scopes the CLI to
  profile launch, plugin management, and configuration inspection;
  profiles are selected with `--profile <name>`; `dsh plugin
  --profile <name> add <package-or-git-spec>` manages plugins.
- A profile is `~/.dsh/profiles/<name>/` (observed: `desktop`,
  `headless`), a pnpm package with `cordis.yml` (an empty root `[]`
  — the tree is composed as patches), `cordis.patch.yml` (id-targeted
  user overrides), `package.json` holding `dsh.profile.bundles`, and
  a `compatibility.json` pinning bundle versions (desktop only,
  observed). The desktop profile pulls `@deepseek-ai/dsh-*` bundles
  plus `@local/*` ones (computer-use driver, honcho-mcp); `bundles/`
  holds out-of-tree bundles.
- In-session introspection: `plugin_manager` and `cordis_inspect`
  (observed).
- Persona: `AGENTS.md` at the home root (observed: "Ponytail, lazy
  senior dev mode"). Credentials `.credentials.yaml`, `.env`,
  `.anonymous-user-id` — never read or edit them.
- Desktop app: Electron state under
  `~/Library/Application Support/@deepseek-ai/dsh-desktop`
  (observed).
- Skill-root priority (setup guide): the project `.dsh` and `.agents`
  roots beat `~/.dsh`; skip linking or copying a skill whose name
  already exists in a higher-priority root.
- Config loader rules (setup guide): in `cordis.patch.yml`, a plain
  `- id:` top-level entry is silently dropped, and `insert` under an
  existing non-group id is rejected as "not a group"; first-party
  plugin packages need no profile `package.json` entry. Compose exit
  status stays 0 even when the loader drops or rejects an entry —
  those problems surface only on stderr. Verify a config write with
  `dsh --profile <name> --dump-config`, grep for the entry id, and
  confirm stderr is empty.
- The CLI/web profile route is the validated one; the desktop profile
  has a separate installation-owned runtime, so verify skill
  discovery there independently (setup guide).
