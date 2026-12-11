---
name: sks-schedule
description:
  "Use when creating, editing, or auditing Hermes cron jobs: job naming,
  prompt shape, the producer contract, toolsets, continuity, idempotency
  keys, and one-shot cleanup."
version: 0.3.2
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - cron
      - scheduling
      - kanban
      - continuity
    related_skills:
      - sks-curate
      - sks-audit
      - sks-triage
      - sks-project
platforms:
  - linux
---

# Cron Jobs

Hermes cron jobs are the agent's own scheduler, not kube CronJobs: a
local JSON store fired by the Hermes ticker, delivering into chats or
kanban. This skill owns the conventions for creating, renaming, and
auditing jobs so the fleet stays legible and idempotent.

## When to Use

- "Create / edit / rename a scheduled cron job."
- "Turn the routine we just ran into a scheduled producer."
- "Defer this until later." — a tracked step that cannot complete in the
  current session becomes a cron job, never prose-parked.
- Auditing the fleet for drift: names, toolsets, continuity, dead one-shots.
- Debugging a watchdog job that stopped reporting.

Don't use for: kube CronJobs in the cluster — that surface belongs to
the manifests tooling; a cron sweep may audit it as a unit, but each
world keeps its own store and tooling. Running the fleet audit sweep
is also not this skill: `sks-sweep` owns the sweep recipe and routes
cron fleet drift via `sks-sweep` `references/cron-fleet.md`.

## The Store and the Tool

- Store: `~/.hermes/cron/jobs.json`. Read it with python for full
  fields; when running under the Hermes harness, read
  `sks-context` for the CLI summary view.
- Mutations: the `cronjob_manage` tool, actions `create`, `update`,
  `remove` keyed by `job_id`. Batched `tool_call` entries must each
  carry `"name": "cronjob_manage"`, and local tools cannot be batched
  into one call — one entry per invocation.
- `enabled_toolsets` and `continuity` are store-supported but only
  reachable through `cronjob_manage` `update`; the CLI flag surface
  lives in `sks-context` when running under the Hermes
  harness.
- `no_agent: true` jobs ignore prompt and skills entirely; their
  script's stdout is delivered verbatim, and EMPTY stdout sends
  nothing at all — that silence is the watchdog contract.

## Procedure

Track the job in the execution ledger: one entry per procedure step, marked
complete only when the step's "Completes when" readback has passed, and marked
skipped with a reason when a step does not apply (e.g. the watchdog wrapper on a
producer that is not a watchdog) — the ledger is the execution record; status
prose only reports outcomes. When running under the Hermes harness, read
`sks-context` for the ledger toolset.

1. Name it `<frequency>-<verb>-<subject>`: verb first naming the
   action the run takes, subject second (`daily-sweep-github`,
   `daily-audit-fleet-health`, `daily-watch-storage-zombies`).
   Renames are cheap — `cronjob_manage update` with the new `name`
   only, id unchanged. Completes when the store readback shows the
   new name on the same id.

2. Freeze the idempotency key prefix. Prompts embed keys like
   `cron:daily-github-notification-sweep:<unit>`; renaming the job
   does NOT rewrite them, and must not — existing kanban cards dedupe
   on the old prefix, so rewriting it spawns twin cards. Completes
   when the renamed job's prompt still carries the old prefix.

3. Write the producer prompt — three parts: an intro naming the
   surface (matching the job name), numbered steps enumerating
   concrete work units with unit identity defined (`<job or object
   id>` plus drift kind), then the kanban-first block — when running
   under the Hermes harness, read `sks-context` for the
   exact card-create command shape.

   The key derives from the unit's stable identity so re-sweeps dedupe
   instead of spawning twins; close the run by delivering counts —
   units found, cards created, cards deduped. Jobs deliver to `origin`
   so the counts land in the origin chat; `local` hides runs from chat
   and is the exception, not the default. A producer answers to the
   `sks-project` admission gate too: before each create, read the
   assignee's in-flight kanban count and skip the create when it is at the
   limit, counting that unit as deferred — the next run finds it again.
   Completes when a fresh run enumerates units and enqueues one card per
   unit without a twin.

3b. **Choose the dispatch lane per unit type.** Kanban-first is the
   default, not the only lane. For each work unit the producer decides:

- Card lane (default) — the fix needs judgment, touches
  anything destructive, or depends on a decision the producer
  cannot make. Wrong action needs a human to undo → card.

- Async lane — the fix is mechanical, safe, reversible, and
  fully codified in the producer's context. Dispatch an isolated
  worker per unit via `sks-async` (delegate fan-out, plain git
  worktrees on jj-less hosts); the worker implements and lands
  through the owning skill's PR contract, re-verifying the drift
  still exists before writing anything.

  The async lane replaces card dedupe with a dispatch ledger: an
  append-only JSONL in the job's state dir recording unit key plus
  dispatch date; the producer skips keys already present. Report
  dispatch counts the same way (units found, dispatched,
  skipped-by-ledger). When a unit is borderline, card it — a stale
  card is cheap, a wrong async write is not. Completes when the
  prompt names its lane rule and the ledger path, if async, and its deferral
  rule for a producer at the admission limit.

4. Defer in-session work through a job, never through prose. A tracked
   todo step that cannot complete now — a gate still running, an external
   event pending, a window that opens later — is deferred by creating a
   Hermes cron job via `cronjob_manage`: one-shot (`schedule` for the
   wakeup time) when the step resumes on a timer, recurring when it needs
   re-checking until a condition holds. The job prompt carries the step's
   done condition and the ledger or PR path to resume; the tracker entry is
   marked with the job id and stays incomplete. "Check back later" prose
   dies with the session context; a job fires without it.
   Completes when the store lists the job, the job id is recorded on the
   tracker entry, and the read-back shows it — when running under the
   Hermes harness, read `sks-context` for the CLI read-back.

5. Set the standard agent config: `continuity: true` and the core
   seven toolsets `terminal, file, web, browser, code_execution,
   skills, kanban`. Skip vision, tts, image_gen and friends — token
   burn, no producer value. Completes when the store lists the seven
   and continuity is set.

   Store shape drift: current hermes builds persist continuity as
   `context_from: ['self']` and carry no `continuity` key at all,
   while the `cronjob_manage` response still echoes
   `"continuity": true`. Verify against
   `context_from == ['self']` on the raw store — a guard asserting
   `continuity is true` fails on a correct config. Pass
   `continuity: true` to create/update as before; the tool
   translates.

6. For watchdogs, go `no_agent` with a silent-when-green wrapper.
   The wrapper recipe — run-time interpreter resolution, the
   fail-loud-on-non-empty branch, parked-husk filtering — is owned by
   `sks-sweep` `references/sweep-scripting.md`; a hardcoded
   `/nix/store/<hash>-env/bin/python3` dies at the next rebuild once
   the store path is GC'd and the job rots with rc=127. Completes when
   a hand-run stays silent on green and prints FAILED on a forced
   failure (bad interpreter path).

7. Remove dead one-shots. A job whose `repeat` completed and whose
   schedule passed is dead weight — remove it, and remove any draft
   directories it left in the skills repo. Completes when the roster
   count drops by one and the id is gone from the store.

## Pitfalls

- **Prose-parked deferrals.** "I'll check back on this" written into a
  status message is a deferral that dies with the session: no trigger
  fires, the step resurfaces only when a human remembers. A blocked
  tracked step defers through `cronjob_manage` — the job carries the done
  condition and resume path, the tracker keeps the job id.
- **A rebuild wipes imperative jobs.** The store holds only
  declaratively provisioned jobs across a hermes rebuild; imperative
  producer jobs vanish silently. After any rebuild, diff the roster
  against the expected fleet before assuming health.
- **Conflating the two cron worlds.** Hermes cron jobs live in
  `jobs.json`; kube CronJobs live in the cluster. A sweep may cover
  both, but each surface keeps its own tooling and its own unit identity.
- **Checkout paths inside scripts.** Sweep scripts that reference a
  git checkout by absolute path break when the checkout moves or a
  rebuild prunes the tree — resolve the current checkout at run time.
- **Guessing job ids.** Always read `jobs.json` for the exact id
  before an `update`/`remove`; a typo'd id either 404s or — worse —
  hits a sibling job.
- **Batching `cronjob_manage`.** Local tools take exactly one call
  entry; batching 14 renames into one `tool_call` is rejected. Fire
  them as separate invocations in one message instead.
- **HTTP 402 Insufficient Balance** on a run is provider-side billing,
  not a job bug; the job re-fires on its next schedule. Say so and
  move on.
- **Paused-without-reason jobs.** `enabled: false` with a null
  `paused_reason` is drift worth a card; the daily cron sweep owns it.

## Verification

Read the store back and confirm the exact fields after any mutation:

```python
import json
jobs = json.load(open('/var/lib/hermes/.hermes/cron/jobs.json'))
if isinstance(jobs, dict): jobs = jobs.get('jobs', jobs)
for j in sorted(jobs, key=lambda x: x.get('name') or ''):
    print(j['id'], j.get('name'), j.get('enabled_toolsets'), j.get('continuity'))
```

- Producer run: units skipped at the admission limit are counted as
  deferred in the run's counts.
- Rename: the new name appears and the id is unchanged.
- Toolset/continuity change: `enabled_toolsets` lists the core seven
  and continuity is set — on current builds that is
  `context_from == ['self']`, not a `continuity` key; confirm the
  field actually flipped, not just that the update call returned.
- Watchdog fix: run the wrapper by hand once; a healthy fleet stays
  silent, and a forced failure (bad python path) must print the
  FAILED line, not exit quietly.
- Removal: the id is gone from the store and the roster count drops
  by one.

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. When running under the Hermes harness, read `sks-context`
  `references/hermes.md` for the harness primitives (execution ledger,
  board/kanban, delegation, CLI).
- `sks-curate` — owns the kanban card lifecycle the producer enqueues into.
- `sks-project` — owns the admission gate a producer answers to.
- `sks-audit` — the fleet-health audit surface a sweep files findings under.
- `sks-triage` — triage rules for the GitHub sweep producer.
- `sks-sweep` — owns the sweep recipe itself: run shape, applies, runtime traps.
