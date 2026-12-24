# Claude Code reference

Read this file when running under Claude Code, Anthropic's coding
agent, whose home is `~/.claude/`. Sections are tagged with the
primitive surfaces of `references/harness.md`. Grounding: the shipped
docs at code.claude.com are tagged "docs"; the local home read
2026-12-24 is tagged "observed" — that host carries the home and the
desktop app, the `claude` CLI is not on PATH. The ledger, board,
delegation, and scheduler sections each locate the skill that carries
that detail.

## (a) Skill discovery and loading

- A skill is a directory holding a `SKILL.md` with YAML frontmatter;
  `name` equals the directory and the `description` carries the trigger
  (docs). Personal skills live in `~/.claude/skills/<name>/`; project
  skills in `.claude/skills/<name>/` (docs).
- Plugins bundle skills, agents, hooks, and MCP servers; plugin skills
  load alongside personal and project skills (docs).
- The registry installer targets Claude Code directly:
  `npx skills add shikanime-labs/skills -a claude-code` — the README
  carries the full install routes.

### Resync this catalog

Copy each skill directory from a clone into `~/.claude/skills/`:

```bash
for d in skills/*/*/; do cp -R "$d" ~/.claude/skills/; done
```

The copy overwrites same-named installed skills; the clone is the
source of truth.

#### Resync after pulling main

```bash
cd /clone && git pull --ff-only
for d in skills/*/*/; do cp -R "$d" ~/.claude/skills/; done
```

With jj: `jj git fetch` then `jj rebase -d main@origin` in the clone
before the copy loop.

#### Verify the load

- The frontmatter `name` equals the directory.
- A fresh session resolves the skill by exact name.

## (b) Execution ledger

Carried in `sks-task` `references/claude.md`.

## (c) Work board

Carried in `sks-task` `references/claude.md`.

## (d) Delegation and fan-out

Carried in `sks-task` `references/fan-out.md`.

## (e) Scheduling

Carried in `sks-schedule` `references/claude.md`.

## (f) CLI and config surface

- CLI (docs): `claude` runs interactive sessions; `claude -p "<prompt>"`
  runs one prompt headless with `--output-format json` or
  `stream-json`; `--continue` and `--resume <id>` re-enter sessions;
  `--permission-mode` and `--allowedTools` scope what a headless run
  may do.
- Settings (docs): `~/.claude/settings.json` at user level;
  `.claude/settings.json` and `.claude/settings.local.json` in a
  project — permissions, hooks, and model defaults. Never edit
  credentials or policy files by hand.
- Hooks (docs): session lifecycle and tool events — session start,
  prompt submit, tool use, stop, and session end among them — fire
  shell commands around the session; they gate and log, they do not
  schedule.
- Home layout (observed): `~/.claude/` holds `projects/` — session
  transcripts under `projects/<escaped-cwd>/<session-id>.jsonl` — plus
  `plugins/`, `backups/`, `cache/`, and `file-history/`. The desktop
  app is `/Applications/Claude.app`.
