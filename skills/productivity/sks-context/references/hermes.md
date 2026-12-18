# Hermes reference

Read this file when running under the Hermes harness. Other harnesses
ship their own task-ledger toolset; catalog skill bodies stay
harness-neutral and name their toolsets only through the harness mapping
files routed by `references/harness.md`. Sections below are tagged with
the primitive surfaces of that interface.

## (a) Skill discovery and loading

The catalog installs into `~/.hermes/skills/`. Read enabled skill state
with `hermes skills list --enabled-only`; the `hermes skills` resync of
this catalog runs through `sks-selfupdate`.

## (b) Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per
work item (gate, review round, investigation phase, issue, or hypothesis
check; one plain entry for a single short action), marked complete only
when the item's gate has passed and the read-back confirms it, and
marked skipped with a reason when the item does not apply — the todo list
is the execution record; status prose only reports outcomes.

## (c) Work board

### Board primitives

A card is created when a unit becomes executable — by `sks-plan` when a
unit is scheduled, by `sks-iterate` when work is picked up — wired to
its dependencies with the harness kanban primitives (`kanban_create`
with `parents`, `kanban_link`; `kanban_schedule` parks a card waiting on
a time or external event), and closed only on verified evidence
(`kanban_complete` with the artifacts in metadata; `kanban_block` with a
`kind` when a unit stalls). The worker receives `HERMES_KANBAN_TASK`
pointing at its claimed card.

### Card lifecycle

A card sits in `todo` until every parent is `done`, then auto-promotes
to `ready`; the dispatcher claims ready cards and spawns the assigned
profile in an isolated workspace. Long units send `kanban_heartbeat(task)`
so the dispatcher sees liveness instead of reclaiming a still-working
card; `kanban_comment` leaves notes durable across worker runs;
`kanban_list` / `kanban_show` read the live board state. A stall is
`kanban_block(kind=dependency|needs_input|capability|transient, reason)`.
An event-gated unit with no parent card to hang the gate on is created
and parked in the same pass — `kanban_create` then
`kanban_block(kind=needs_input, reason=<the gate>)` — because a created
card sits `ready` and can be claimed before a later park lands; the
gate lifts with `kanban_comment` (gate satisfied, evidence) followed by
`kanban_unblock`. Close with `kanban_complete(summary, metadata)` —
`changed_files` / `findings`, the PR url and the squash commit go in
metadata. A child self-report is never proof: `kanban_show` the card and
verify its completion metadata against the real artifacts before closing
it. When the harness has no kanban, degrade gracefully — the issue and
execution ledger carry the work state alone; record the no-op.

### Per-workflow board usage

- `sks-plan` projects the plan onto the board: one card per unit
  (`kanban_create(title, assignee, body, parents=[ids], priority,
  skills=[...])`) with the issue link and an acceptance-criteria pointer
  in the body — the card references the issue, never restates it —
  assignee set to the profile that will run the unit, priority mirroring
  the plan ordering; dependency order rides the graph, and time-gated
  units park with `kanban_schedule` against their Start date.
- `sks-async` mirrors the fan-out tree onto the board: one card per leaf
  with `parents=[ids]` / `kanban_link` edges reproducing the tree
  exactly — depth (B needs A) and joins (C needs A and B); the parent
  re-verifies each leaf gate before closing its card.
- `sks-swarm` runs one card per unit under a parent swarm card; the
  assignee is the profile or host that will run the unit.
- `sks-bulk` treats the board as the resumability layer for big batches:
  one card per target (or per target batch), so an interrupted sweep
  resumes from the board instead of re-driving the whole plan file.
- `sks-dev` and `sks-land` keep the unit's card around the lifecycle:
  claim it at loop start, or create it with the issue reference and
  `parents` for dependencies. While landing is blocked — unresolved
  review threads, red CI, a ruleset wall — the card goes `kanban_block`
  with `kind=dependency` for review or parent work and `kind=transient`
  for CI flake or infra, so the board reflects reality instead of a card
  stuck `running` over a merged PR. On landing the card closes with the
  PR url, the squash commit, and the verification evidence in metadata.
- `sks-project` and `sks-milestone` reconcile board/GitHub drift: when a
  card completes, the Projects Status follows in the same unit; when a
  human moves a Projects item, the card follows via `kanban_comment` /
  `kanban_show` reconciliation. A card stuck `running` or `blocked` whose
  issue has moved — closed, retitled, or off the milestone — is drift:
  surface it in the audit report, do not silently re-file the card.

## (d) Delegation and fan-out

Delegation to child agents uses the `delegate_task` toolset: children are
in-process — same session, results return to the parent directly, and the
fan-out dies with the session. The body's delegation-vs-cards rule
decides which of the two to use.

## (e) Scheduling

- `hermes cron list` shows the job summary used as the read-back gate;
  `hermes cron edit` has no `--toolsets` flag — `enabled_toolsets` and
  `continuity` are store-supported but only reachable through
  `cronjob_manage` `update`.
- Cron producers create their card kanban-first; the idempotency key
  derives from the unit's stable identity so re-sweeps dedupe instead of
  spawning twins:

```text
hermes kanban create '<title>' \
  --body '<id, drift found, one-line fix>' \
  --assignee default --skill sks-curate --priority 55 \
  --created-by cron \
  --idempotency-key 'cron:<job-name>:<unit identity>' --json

### Store, mutations, and drift

- The store is one `jobs.json` roster keyed by immutable ids; read it
  with python for full fields — `/var/lib/hermes/.hermes/cron/jobs.json`
  from a session shell, `~/.hermes/cron/jobs.json` in the home layout.
- `cronjob_manage` actions `create`, `update`, `remove` are keyed by
  `job_id`; a one-shot sets `schedule` to the wakeup time, a recurring
  job carries its interval. Renames go through `update` with the new
  `name` only — id and prompt unchanged.
- Batching rule: batched `tool_call` entries must each carry `"name":
  "cronjob_manage"`, and local tools cannot be batched into one call —
  one entry per invocation.
- Producer config: continuity on and the core seven toolsets —
  `terminal`, `file`, `web`, `browser`, `code_execution`, `skills`,
  `kanban`. Skip vision, tts, image_gen and friends — token burn, no
  producer value. Delivery targets: `origin` lands output in the origin
  chat, `local` hides runs — exception, not the default.
- `no_agent: true` jobs ignore prompt and skills entirely; the script's
  stdout is delivered verbatim, and empty stdout sends nothing — that
  silence is the watchdog contract. `enabled: false` with a null
  `paused_reason` is drift worth a card; the daily cron sweep owns it.
- **The continuity-shape pitfall.** Current builds persist continuity
  as `context_from: ['self']` and carry no `continuity` key at all,
  while the `cronjob_manage` response still echoes `"continuity": true`
  — verify against `context_from == ['self']` on the raw store.
- **Two cron worlds.** Hermes cron jobs live in `jobs.json`; a kube
  CronJob lives in the cluster. A sweep may cover both, but a kube
  CronJob never reads or writes `jobs.json`.

## (f) CLI and config surface

The `hermes` CLI is the harness's own operation surface outside a
session — taps and the `hermes skills` resync of this catalog run
through it (`sks-selfupdate`). Skill bodies never invoke it directly;
Hermes-specific operation loads through this file.

- Read card state from a shell with
  `hermes kanban --board <slug> list --tenant <tenant> --json` — `--board`
  precedes the subcommand, and cards are not rows in the profile's
  session store.
- The home layout is `~/.hermes/`: `kanban.db`, `state.db`, `sessions.db`,
  `cron/`, `skills/`, plus gateway state.
- The admission gate counts active cards against the limit — REFUSE at
  or over, ADMIT below. A harness without `hermes` has no kanban read: the
  Projects verdict alone decides.
- `terminal(background=true)` can reject `notify` — bool and list forms
  alike, "notify must be true/false or a list" — a parameter-coercion quirk,
  not a bad value; retrying the same parameter is the wasted round trip.
  Launch the job with `heartbeat=<seconds>` instead: it implies
  notify-on-exit and adds liveness ticks, harmless for a one-shot job.
- A background wrapper that redirects a script's output and then echoes
  its own line exits 0 whatever the script returned: a landing script
  that stopped on `STOP: gates moved` with `exit=1` was reported as exit
  code 0. Read the script's own `exit=` line, or let the wrapper exit
  with the script's status.

```bash
hermes kanban list --assignee <profile> --json \
  | jq -e --argjson limit "$LIMIT" '[.[]\
      | select(.status == "running" or .status == "review")]
    | "kanban active=\(length) limit=\($limit) "
      + (if length >= $limit then "REFUSE" else "ADMIT" end)'
```

## Media and Screen

The harness carries a visual surface beside the six primitives:

- `vision_analyze` loads an image — local path, url, or screenshot
  capture path — into the conversation so the agent can see it. The
  fleet's default models are vision-capable, so pasted or attached
  images ride the session natively; `vision.replay_recent_images`
  replays recent ones on follow-up turns.
- Agent Screen streams a per-agent desktop: TigerVNC and Xfce are
  baked into the automata containerdisk, so
  `hermes computer-use screen status` reports installed and stays the
  probe. The ephemeral root drops the screen at every boot, but
  `bot_desktop.auto_start: true` in the profile config brings it back
  on the first `computer_use` or headed-browser call, and the idle
  auto-stop (`bot_desktop.idle_stop_minutes`, default 30) takes it
  down when unused. A human views it in Hermes Desktop under Bots →
  this bot → Screen.
