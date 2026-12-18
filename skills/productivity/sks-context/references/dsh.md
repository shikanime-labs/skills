# dsh reference (DeepSeek harness)

Read this file when running under dsh, the DeepSeek harness
(cordis-based, "everything is a plugin"), whose home is `~/.dsh/`.
Sections are tagged with the primitive surfaces of
`references/harness.md`. Grounding, read 2026-12-18 against the
running install (`@deepseek-ai/dsh` 0.3.0-rc.4, desktop profile):
the shipped package manifest, the shipped scheduler guide, and the
public CLI guide are tagged "docs"; the session tool surface and the
local home layout are tagged "observed".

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

With jj: `jj git fetch` then `jj rebase -d main@origin` in the clone
before the copy loop.

#### Verify the load

- The skill resolves through the `skill` tool by exact name in a
  fresh session.
- The frontmatter `name` equals the directory.

## (b) Execution ledger

- The ledger is the harness `todo_write` tool (observed): one entry
  per work item with statuses `pending`, `in_progress`, `completed`
  — complete only on read-back evidence, skipped with a reason when
  the item does not apply.
- Sessions persist as
  `~/.dsh/sessions/<encoded-cwd>/session-<uuid>/session.v4.jsonl.zstd`
  plus a `session.lock` (observed); the jsonl is the durable record
  (observed types: `turn/start`, `step/start`, `step/end`,
  `user/message`, `subagent/descriptor`, `model/selection`).

## (c) Work board

- No kanban or team store exists in the home (observed):
  `storages/` holds `workspace.json`, `session_projcache`,
  `remote_config`, CUA permissions, and forge-panel change requests.
  The goals ledger is the durable work queue instead:
  `create_goal(objective, max_goal_rounds)` declares it,
  `get_goal()` reads it back with its id and revision, and
  `update_goal` drives it with `action: edit`, `pause`, `resume`,
  `complete`, or `blocked` (observed). Goals survive across
  automatic continuation rounds.
- `update_goal` is revision-gated (observed): a stale revision
  returns a conflict instead of overwriting, and `blocked` marks the
  concrete blocker as `blocked_reason`.
- The agent tree is the second surface (observed): `list_agents`
  reads every reachable agent and `send_message` reaches any of
  them.
- The task tree decomposes a goal into checkable leaves (observed):
  `timeline_tree` starts or selects the goal's tree,
  `timeline_tasks` writes tasks in batches — id, title, parent
  edges, status pending, active, paused, blocked, done, or retired,
  done counts and weights — `timeline_pull` names the runnable
  leaves in priority order with blockers named, and `timeline_read`
  plus `timeline_reply` carry the plan, reports, and discussions.
  Parent edges gate the leaves; a leaf closes only when its gate
  passes and the read-back confirms it.
- Degradation per `references/harness.md`: dsh has no kanban, so the
  issue plus the ledger carry the work state; a long-running
  objective rides a goal.

## (d) Delegation and fan-out

- `subagent(description, prompt, name?, provider/model?)` spawns a
  fresh-context child that returns its result to the parent;
  `subagent_fork` instead inherits the conversation's completed
  turns (observed). `workflow` scripts large multi-agent fan-outs.
  `send_message` steers a running child or continues a finished
  one; `list_agents` reads the tree (observed).
- The fan-out dies with the session, like any in-process delegation
  (observed). Per `sks-async`'s delegation mapping: one
  fresh-context child per leaf and the goal carries the contract;
  session records carry each child's `delegationDepth`.

## (e) Scheduling

- The reminder tools manage recurring prompts (docs: shipped
  scheduler guide; observed in the session toolset):
  `schedule_create(title, prompt, rrule, target)` takes a name, an
  instruction, a start time in UTC or an IANA zone, and
  an RFC 5545 repeat rule. The target delivers to `this_session`,
  `new_once`, or `new`: this conversation; one new conversation its
  first delivery creates; or a new conversation at every delivery,
  using this conversation's working directory and preset.
- `schedule_list` lists the reminders of every conversation, active
  first; `schedule_view` reads one; `schedule_edit` changes name,
  instruction, rule, or target and pauses, resumes, or deletes one
  by id, keeping the task id and saved delivery records (docs).
- Delivery is not exactly-once (docs): a Host restart sends an
  overdue one-shot or the latest missed occurrence of a recurring
  task; closing the Host stops scheduling; saved delivery records
  confirm inbox persistence, not model completion.
- Docs: the `standard`, `cordis`, and `ptc` presets declare the four
  reminder tools; `minimal` and `chat` declare neither; a delegated
  subagent sees the tools but every call is refused. Degradation per
  `references/harness.md`: a profile without the Schedule service or
  a preset without the reminder tools records the no-op (the
  observed `headless` profile's bundles list none).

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
