# Catalog Resync

Install and resync routes for this catalog into a Mistral Vibe home. The
routing doctrine lives in `SKILL.md`; read this when installing, updating,
or troubleshooting skill loading in Vibe.

## Install routes

From a clone of this repo:

```bash
# Route 1 — copy every skill into a user-global skills directory
for d in skills/*/*/; do cp -R "$d" ~/.vibe/skills/; done
for d in skills/*/*/; do cp -R "$d" ~/.agents/skills/; done
```

Route 2 — leave the clone in place and point `skill_paths` at it in
`~/.vibe/config.toml`, one entry per category directory:

```toml
skill_paths = [
  "/clone/skills/autonomous-ai-agents",
  "/clone/skills/devops",
  "/clone/skills/productivity",
  "/clone/skills/security",
  "/clone/skills/software-development",
]
```

Route 3 — registry install with a skills.sh-compatible installer that
targets Vibe:

```bash
npx skills add shikanime-labs/skills --skill sks-vibe -g
npx skills add shikanime-labs/skills -g
```

`skill_paths` is the first entry in the discovery order, so route 2 shadows
any same-named copy in `~/.vibe/skills/`. Each skill travels as its whole
directory: `SKILL.md` and `references/` load, while `evals/` stays behind
scanners via `.skillignore` and Vibe never reads it.

## Resync after pulling main

```bash
cd /clone && git pull --ff-only
for d in skills/*/*/; do cp -R "$d" ~/.vibe/skills/; done
```

With jj: `jj git fetch` then `jj rebase -d main@origin` in the clone before
the copy loop.

A running session picks up new or edited skills on its own. When it does
not — a sandboxed session or `file_watcher_for_autocomplete` off — run
`/reload` in the CLI; in Desktop start a new session, which reads
`config.toml` and the skills directories fresh. Hooks and agents load only
at startup, so restart the app for those.

## Verify the load

- The `/` slash menu lists the skill with a scope prefix: `user · …` for
  `~/.vibe/skills/`, `project · …` for a trusted project.
- Loading it through the `skill` tool returns the body, and the frontmatter
  `name` equals the directory.
- A duplicate name lower in the discovery order is skipped and logged once
  per process as shadowed; catalog names are `sks-*` or `cpn-*`, so they
  never collide with the `vibe:*` built-ins.

## Pitfalls

- Project `.vibe/skills/` only loads in a trusted folder; `vibe -p` never
  trusts, so pass `--trust`.
- Copying over an existing skill directory replaces it whole; remove the old
  directory first when a skill was renamed.
- Registry skills are materialized under `VIBE_HOME`; do not hand-edit them.
