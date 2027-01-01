---
name: sks-schedule
description: >-
  Use when creating, editing or auditing scheduled agent jobs, or running or
  authoring a sweep: job naming, producer contract, idempotency keys, silent
  when green, who applies a finding.
user-invocable: false
version: 0.7.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-project
      - sks-task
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
      - sks-autopilot
      - sks-harness
      - sks-task
platforms:
  - linux
---

# Cron Jobs

The scheduler primitive: recurring prompts run on an interval or at a
time, keyed by a stable idempotency key, delivering into chats or
kanban. This skill owns the conventions for creating, renaming, and
auditing jobs so the fleet stays legible and idempotent. The concrete
store, mutation tool, and read paths are harness mechanics — see this
skill's `references/hermes.md`. Automation-policy jobs come
from `sks-autopilot`, which loads this skill to create them — the roster
entry is the policy record, created and audited under the conventions below.

## When to Use

- Running or writing a sweep (cron fleet, repo hygiene, notifications, sops), or
  a sweep that reports nothing: read `references/sweep.md`.
- "Create / edit / rename a scheduled cron job."
- "Turn the routine we just ran into a scheduled producer."
- "Defer this until later." — a tracked step that cannot complete in
  the current session becomes a scheduled job, never prose-parked.
- Adding a job beside others, or a fleet that is crowded, costly or repeats
  itself: read `references/roster.md`.
- Auditing the fleet for drift: names, tool access, continuity, dead
  one-shots.
- Debugging a watchdog job that stopped reporting.

Don't use for: kube CronJobs in the cluster — that surface belongs to
the manifests tooling; a cron sweep may audit it as a unit, but each
world keeps its own store and tooling. Running or authoring a sweep has its own
recipe: read `references/sweep.md`, which routes cron fleet drift to
`references/cron-fleet.md`.

## The Store and the Tool

- The store: one job roster keyed by immutable ids; read it back
  after any mutation, full fields.
- Mutations: the harness's job-management tool, actions keyed by the
  job id; renames change the name only — the id and the prompt are
  unchanged.
- The standard agent config: continuity on and the core work
  toolsets, no media generators — token burn, no producer value.
- A script-only job skips the agent turn entirely; the script's
  stdout is the delivery, and empty stdout sends nothing — silence
  is the watchdog contract.
- The concrete store path, read snippet, mutation tool, batching
  rule, toolset names, and the script-only field: see this skill's
  `references/hermes.md`; under dsh, Mistral Vibe, or Claude
  Code, read that harness's file beside it.

## Procedure

Before creating a job, check in `references/roster.md` that no job or webhook
already covers it, and pick its frequency and time there.

Track the job in the execution ledger: one entry per procedure step, marked
complete only when the step's "Completes when" readback has passed, and marked
skipped with a reason when a step does not apply, such as the watchdog wrapper
on a producer that is not a watchdog (`sks-task`).

1. Name it `<frequency>-<verb>-<subject>`: verb first naming the
   action the run takes, subject second: `daily-sweep-github`,
   `daily-audit-fleet-health`, `daily-watch-storage-zombies`.
   Renames are cheap — update the job's name only, id unchanged.
   Completes when the store readback shows the new name on the same
   id.

2. Freeze the idempotency key prefix. Prompts embed keys like
   `cron:daily-github-notification-sweep:<unit>`; renaming the job
   does NOT rewrite them, and must not — existing kanban cards dedupe
   on the old prefix, so rewriting it spawns twin cards. Completes
   when the renamed job's prompt still carries the old prefix.

3. Write the producer prompt — three parts: an intro naming the
   surface, matching the job name; numbered steps enumerating
   concrete work units with unit identity defined as `<job or object
   id>` plus drift kind; then the kanban-first block — read this skill's
   `references/hermes.md` for the exact card-create command shape.

   The key derives from the unit's stable identity so re-sweeps dedupe
   instead of spawning twins; close the run by delivering counts —
   units found, cards created, cards deduped. Deliver where the
   counts land in a chat the operator reads; hidden delivery is the
   exception, not the default. A producer answers to the
   `sks-project` admission gate too: before each create, read the
   assignee's in-flight kanban count and skip the create when it is
   at the limit, counting that unit as deferred — the next run finds
   it again. Completes when a fresh run enumerates units and enqueues
   one card per unit without a twin.

   Choose the dispatch lane per unit type. Kanban-first is the
   default, not the only lane. For each work unit the producer decides:

   - Card lane, the default — the fix needs judgment, touches anything
     destructive, or depends on a decision the producer cannot make.
     Wrong action needs a human to undo — card.

   - Async lane — the fix is mechanical, safe, reversible, and fully
     codified in the producer's context. Dispatch an isolated worker per
     unit via `sks-task` — delegate fan-out in fresh git worktrees; the worker
     implements and lands through the owning skill's PR contract, re-verifying
     the drift still exists before writing anything.

   The async lane replaces card dedupe with a dispatch ledger: an
   append-only JSONL in the job's state dir recording unit key plus
   dispatch date; the producer skips keys already present. Report
   dispatch counts the same way — units found, dispatched,
   skipped-by-ledger. When a unit is borderline, card it — a stale card
   is cheap, a wrong async write is not. Completes when the prompt names
   its lane rule and the ledger path, if async, and its deferral rule
   for a producer at the admission limit.

4. Defer in-session work through a job, never through prose. A
   tracked todo step that cannot complete now — a gate still running,
   an external event pending, a window that opens later — is deferred
   by creating a scheduled job on the scheduler: one-shot when the
   step resumes on a timer, recurring when it needs re-checking until
   a condition holds. The job prompt carries the step's done
   condition and the ledger or PR path to resume; the tracker entry
   is marked with the job id and stays incomplete. "Check back later"
   prose dies with the session context; a job fires without it.
   Completes when the store lists the job, the job id is recorded on
   the tracker entry, and the read-back shows it — per this skill's
   `references/hermes.md` for the CLI read-back.

5. Set the standard agent config: continuity on and the core work
   toolsets; skip the media generators — token burn, no producer
   value. Completes when the store lists the configured toolsets and
   continuity is set.

6. For watchdogs, run the wrapper script directly with no agent turn;
   the wrapper recipe — run-time interpreter resolution, the
   fail-loud-on-non-empty branch, parked-husk filtering — is owned by
   `references/sweep-scripting.md`; a hardcoded
   `/nix/store/<hash>-env/bin/python3` dies at the next rebuild once
   the store path is GC'd and the job rots with rc=127. Completes
   when a hand-run stays silent on green and prints FAILED on a
   forced failure with a bad interpreter path.

7. Remove dead one-shots. A one-shot whose schedule passed is dead
   weight — remove it, and remove any draft directories it left in
   the skills repo. Completes when the roster count drops by one and
   the id is gone from the store.

## Pitfalls

- **Prose-parked deferrals.** "I'll check back on this" written into
  a status message is a deferral that dies with the session: no
  trigger fires, the step resurfaces only when a human remembers. A
  blocked tracked step defers through a scheduled job — the job
  carries the done condition and resume path, the tracker keeps the
  job id.
- **A rebuild wipes imperative jobs.** The store keeps only
  declaratively provisioned jobs across a harness rebuild; imperative
  producer jobs vanish silently. After any rebuild, diff the roster
  against the expected fleet before assuming health.
- **Checkout paths inside scripts.** Sweep scripts that reference a
  git checkout by absolute path break when the checkout moves or a
  rebuild prunes the tree — resolve the current checkout at run time.
- **A run that ends `ok` but did nothing.** A refused write or a script that
  can't be found still leaves a good status. Read the output of the last run
  before you call a job healthy.
- **Guessing job ids.** Always read the store for the exact id before
  an update or remove; a typo'd id either 404s or — worse — hits a
  sibling job.
- **HTTP 402 Insufficient Balance** on a run is provider-side
  billing, not a job bug; the job re-fires on its next schedule. Say
  so and move on.
- **Paused-without-reason jobs.** A job disabled with no recorded
  reason is drift worth a card; the fleet-health audit owns it.

## Verification

Read the store back and confirm the exact fields after any mutation.
The store path and the read snippet: see this skill's
`references/hermes.md`.

- Producer run: units skipped at the admission limit are counted as
  deferred in the run's counts.
- Rename: the new name appears and the id is unchanged.
- Toolset or continuity change: confirm the field actually flipped on
  the raw store, not just that the update call returned — persisted
  shapes can drift from what the response echoes.
- Watchdog fix: run the wrapper by hand once to verify silence on
  green; a forced failure with a bad python path must print the
  FAILED line, not exit quietly.
- Removal: the id is gone from the store and the roster count drops
  by one.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first.
- This skill's harness references — `references/hermes.md`: the store shape, the
  mutation tool and its rules, the read-back gate, the kanban-first card shape,
  and the drift pitfalls behind the pointers above; `references/dsh.md`,
  `references/vibe.md`, and `references/claude.md`:
  those harnesses' scheduler mechanics.
- `sks-task` — carries the kanban card lifecycle, per harness, that the producer
  enqueues into.
- `sks-project` — owns the admission gate a producer answers to.
- `sks-audit` — the fleet-health audit surface a sweep files findings
  under.
- `sks-triage` — triage rules for the GitHub sweep producer.
- `references/sweep.md` — owns the sweep recipe itself: run shape, applies,
  runtime traps.
- `references/roster.md` — owns which jobs exist, how often and when they run.
