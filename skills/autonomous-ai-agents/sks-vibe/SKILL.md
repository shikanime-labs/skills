---
name: sks-vibe
description:
  Use when operating Mistral Vibe, CLI, Desktop, or ACP editors, or installing
  this catalog into Vibe — skill discovery order, config.toml and VIBE_* env
  surface, Desktop-vs-CLI differences.
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - vibe
      - mistral-vibe
      - skills
      - config
      - desktop
    related_skills:
      - sks-selfupdate
      - sks-context
      - sks-edit
platforms:
  - linux
  - macos
  - windows
---

# Vibe Integration

Mistral Vibe is a coding agent that runs on three surfaces: the Vibe CLI,
Vibe Desktop, and editors connected through ACP. This skill covers the shared
surface: where Vibe keeps config and skills, how skill discovery orders its
search paths, and how this catalog installs into a Vibe home. It is
distilled from Vibe's own shipped docs — `vibe:vibe`, `desktop:desktop`, and
`skill-creator` — not from generic advice. Per-app detail lives in
`references/desktop.md` and `references/cli.md`; the catalog install and resync
loop lives in `references/resync.md`.

## When to Use

- The user asks anything about Vibe itself, even by indirect name such as
  "this tool" or "you": how to configure it, where a setting or file lives,
  or why the agent did or did not act.
- A task needs this catalog's skills inside Vibe: install, resync, or
  troubleshoot skill loading.
- The user asks whether a CLI command, flag, or slash command works in Vibe
  Desktop, or what a workbench tab or a `desktop.*` tool does.
- A config edit is in scope: `~/.vibe/config.toml`, a trusted project's
  `.vibe/`, or a `VIBE_*` / `LOG_*` environment variable.

## When NOT to Use

- Hermes-side operation — taps and `hermes skills` resync — is
  `sks-selfupdate`, not this skill.
- Authoring or curating catalog skills is `sks-edit` and `sks-curate`.

## Skill Discovery

Each skill is a directory holding a `SKILL.md` with YAML frontmatter, loaded
on demand. Search order, first match wins:

1. `skill_paths` entries from `config.toml`
2. `.vibe/skills/` in the trusted project directory
3. `.agents/skills/` in the trusted project directory
4. `~/.vibe/skills/`, user global
5. `~/.agents/skills/`, user global, the Agent Skills standard

Rules that bite:

- Project paths load only in a trusted folder. The trust database lives in
  `~/.vibe/trusted_folders.toml`; programmatic mode `vibe -p` never prompts
  and never trusts, and `--trust` trusts the cwd for one invocation only.
- A skill that loses its name is logged as shadowed. Built-in skills are
  named `vibe:<name>`, so catalog names such as `sks-*` never collide with
  them.
- With `experimental_enable_registry_skills` the nearest scope wins instead:
  project files, then project pins, then global files, then global pins.
- The model loads a skill through the `skill` tool; a `user-invocable` skill
  also resolves from `/skill-name`. `user-invocable: false` skills are
  model-only. A built-in command wins over a skill of the same name in the
  slash menu.
- Frontmatter `name` should equal the directory name. The `description` is
  the only text the model sees before loading, so it carries the trigger.

## Config and Env Surface

`VIBE_HOME` overrides the default `~/.vibe`. All user-level state lives
there: `config.toml`, `hooks.toml`, `.env` — never read or edit it, API keys
only — `trusted_folders.toml`, `skills/`, `agents/`, `prompts/`,
`logs/vibe.log`, and `logs/session/`. In a trusted folder the project's
`.vibe/` adds `config.toml`, `hooks.toml`, `skills/`, `agents/`, and
`prompts/`, and overrides the user file.

- Any config field overrides through a `VIBE_` prefixed env var, for example
  `VIBE_ACTIVE_MODEL`. `VIBE_STRICT_CONFIG=1` refuses a config that holds
  settings Vibe does not use instead of warning about them.
- `LOG_LEVEL` sets the level of `$VIBE_HOME/logs/vibe.log`, `LOG_MAX_BYTES`
  its rotation size, and `DEBUG_MODE=true` forces DEBUG.
- Edit config safely: back up the file once, edit only the lines of the
  setting, respect TOML table placement, parse the result with `tomllib`,
  then `/reload` in the CLI or start a new session in Desktop. A broken
  `config.toml` fails new and resumed sessions until repaired by hand.
- Never read, display, or edit `~/.vibe/.env` or any project `.env`; tell
  the user to edit those themselves.

## Resync This Catalog

Three install routes, all landing in the discovery paths above:

1. Copy each skill directory from a clone of this repo into
   `~/.vibe/skills/` or `~/.agents/skills/`.
2. Point `skill_paths` in `config.toml` at the category directories of a
   clone, one entry per `skills/<category>/`.
3. Use a registry installer that targets Vibe, for example
   `npx skills add shikanime-labs/skills --skill sks-vibe -g`.

Track the install in the harness todo toolset (`todo_list`): one entry per
skill installed, marked complete only when the skill loads in a Vibe session
and has been read back, and marked skipped with a reason when a route does
not apply — the todo list is the execution record; status prose only
reports outcomes.

Read `references/resync.md` when installing, updating, or troubleshooting
this catalog in a Vibe home; it carries the exact commands, the shadowing
notes, and the reload rules.

## Desktop vs CLI

Desktop and the CLI share `~/.vibe`, the same app server, and the same
agent, so every config fact above holds in both; a change made in one app
shows in the other. Desktop adds the workbench — Files, Git Changes,
Terminal, Browser, Subagents, and Background processes panels, the dock,
and the `desktop.*` tab tools — and restricts the composer to `/compact`
and `/goal`. The CLI keeps the flags and slash commands Desktop lacks.

Read `references/desktop.md` when the question names Vibe Desktop — panels,
the dock, sessions, the plugins page — and `references/cli.md` when it names
the CLI — flags, slash commands, `vibe config schema`.

## Plugins

Vibe plugins are Agent Plugins 1.0 packages: a `plugin.json` manifest plus
optional `skills/`, `mcp.json`, `hooks.toml`, knowledge, agents, libraries,
and connectors, discovered under `.vibe/plugins/` in a trusted project and
`~/.vibe/plugins/` at user level. Vibe also adapts foreign plugin formats
— Claude Code, Codex, Kimi, OpenCode — but those contribute only skills and
MCP servers. This catalog ships skills, not plugins; authoring one is the
`create-plugin` domain.

## Pitfalls

- Trust gates project scope: `.vibe/skills/` in an untrusted folder never
  loads, and `vibe -p` never prompts, so pass `--trust`.
- First match wins: a project skill shadows the same-named user skill, and
  the loser is only logged as shadowed.
- A running session picks up new or edited skills on its own; when it does
  not, `/reload` in the CLI or a new session in Desktop.
- Desktop has no `/config`, `/reload`, or command-line flags. Edit
  `config.toml` and start a new session instead of inventing menu
  equivalents.
- Never read `.env` files to check keys; the user edits them.

## Verification

```bash
# frontmatter name equals the directory sks-vibe, description under 200 chars
# the / menu shows the skill with a user scope prefix in CLI or Desktop
# config parses:
# python3 -c 'import tomllib; tomllib.load(open("~/.vibe/config.toml", "rb"))'
# registered: grep -c sks-vibe README.md skills.json package.json
```

## See also

- `sks-selfupdate` — the whole-catalog curate, land, and resync pass on the
  Hermes side.
- `sks-context` — the ecosystem map and shared assumptions for org repos.
- `sks-edit` — authoring new catalog skills and their evals.
