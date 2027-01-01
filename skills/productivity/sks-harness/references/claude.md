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

#### Verify the load

- The frontmatter `name` equals the directory.
- A fresh session resolves the skill by exact name.

## (b) Execution ledger

Carried in `sks-task` `references/claude.md`.

## (c) Work board

Carried in `sks-task` `references/claude.md`.

## (d) Delegation and fan-out

Carried in `sks-task` `references/fan-out.md` for one goal. Projects, where a
coordinator starts one thread per goal, and the choice between subagents, agent
view, agent teams, workflows and projects are in `sks-coordinate`.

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

### Long-term memory

- A project thread in the cloud reads the project's memory: `MEMORY.md` is the
  index, with one file per subject. Keep a line per file in the index, and
  details in the file.
- A local session keeps its own memory on that machine only. Whatever another
  harness or person needs goes to a layer they can read: `sks-doc`
  `references/knowledge.md`.

### Cloud sessions and projects

Observed 2026-12-27, in project threads that run in cloud containers:

- The container is temporary and holds no credential of the person's
  machine. Push work that must last; put files for the person in the
  project's shared folder.
- Two routes reach the person's machine: folder access, for files, and a
  Remote Control session, for commands, builds and signed-in tools such as
  `kubectl`. Only the second sees their local accounts.
- Auto mode judges a risky step by the person's own typed words in that
  session. A tap on a card, a bare "yes", or a relay from another session may
  not reach it. Ask for one sentence that names the PR or host, the account
  and the step, then try once more.
- Combine nothing with a write that may be blocked: run the read-only checks
  in their own call, so a refusal does not cost their result.
- Check the finished state from the source, not from the last command's exit
  code: the merged sha on `main`, the live object, the running generation.
- Work ends with the turn. A wait belongs to a PR subscription or a
  scheduled check, never to a sleep.
- Decrypted secrets must not reach the transcript, which is stored. Send the
  output of a decrypt check to `/dev/null`.
