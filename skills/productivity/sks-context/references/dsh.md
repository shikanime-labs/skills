# dsh reference (DeepSeek harness)

Read this file when running under dsh, the DeepSeek harness
(github.com/deepseek-ai/deepseek-harness, cordis-based, "everything is a
plugin"), whose home is `~/.dsh/`. Sections are tagged with the primitive
surfaces of `references/harness.md`. Every path below was read in the
local install; public behavior is from the harness docs (deepseekdocs.com
CLI guide, dsh.hicyou.com bluebook) and marked "docs".

## (a) Skill discovery and loading

- Skills live in `~/.dsh/skills/<name>/SKILL.md` with frontmatter `name`,
  `description`, and `whenToUse` (observed: `github`, `caveman`,
  `ponytail-*`, `megacave`, ...).
- A session loads a skill through the harness `skill` tool (observed in
  session transcripts). Docs: skills also load from `.agents/skills/`.

## (b) Execution ledger

- The ledger is the harness `todo_write` tool (observed in session
  transcripts): one entry per work item, complete only on read-back
  evidence, skipped with a reason when not applicable.
- Sessions persist as
  `~/.dsh/sessions/<encoded-cwd>/session-<uuid>/session.v4.jsonl.zstd`
  plus a `session.lock`; the jsonl is the durable record (record types
  observed: `tool/call`, `tool/result`, `step/start`, `step/end`,
  `assistant/message`, `user/message`, `turn/start`, `turn/end`).

## (c) Work board

- This install has no board: no kanban, goals, or team store in the home.
- `storages/workspace.json` (`unit` / `global`, `workspaceIds`,
  `archivedSessionIds`) and `storages/session_projcache/sessions` track
  workspaces and sessions — the closest thing to a work registry.
- Degradation per `references/harness.md`: the issue plus the ledger
  carry the work state; record the no-op.

## (d) Delegation and fan-out

- Subagent fan-out is in-session: session records carry a
  `delegationDepth` field and `subagent/model-selection-policy` events
  (observed). The fan-out dies with the session, like any in-process
  delegation.

## (e) Scheduling

- No scheduler in this install: the studied profiles
  (`profiles/*/package.json`) list only agent, UI, and LLM bundles in
  `dsh.profile.bundles` (`@deepseek-ai/dsh-base`, `@deepseek-ai/dsh-headless`,
  ...), and the home holds no cron store.
- Degradation per `references/harness.md`: record the no-op; schedule
  outside the harness (system cron, launchd) until a scheduler plugin is
  added to a profile.

## (f) CLI and config surface

- CLI (docs): `npx @deepseek-ai/dsh` on Node >= 22.19; profiles are
  selected with `--profile <name>`; `dsh plugin --profile <name> add
  <package-or-git-spec>` manages plugins.
- A profile is `~/.dsh/profiles/<name>/` (observed: `desktop`,
  `headless`), a pnpm package with `cordis.yml` (an empty root `[]` —
  the tree is composed as patches), `cordis.patch.yml` (id-targeted
  user overrides, `!!js` expressions allowed), `package.json` holding
  `dsh.profile.bundles`, and a `compatibility.json` pinning bundle
  versions. The desktop profile pulls `@deepseek-ai/dsh-*` packages plus
  `@honcho-ai/dsh-honcho`; `bundles/` holds out-of-tree bundles.
- In-session introspection: `plugin_manager` and `cordis_inspect_*` tools
  (observed in transcripts).
- Persona: `AGENTS.md` at the home root (observed: "Ponytail, lazy senior
  dev mode"). Credentials `.credentials.yaml`, `.env`,
  `.anonymous-user-id` — never read or edit them.
- Desktop app: Electron state under
  `~/Library/Application Support/@deepseek-ai/dsh-desktop`.
