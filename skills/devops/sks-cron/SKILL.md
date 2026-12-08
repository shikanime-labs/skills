---
name: sks-cron
description:
  "Use when creating, editing, or auditing Hermes cron jobs: job naming,
  prompt shape, the producer contract, toolsets, continuity, idempotency
  keys, and one-shot cleanup."
version: 0.1.0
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
platforms:
  - linux
---

# sks-cron

Hermes cron jobs are the agent's own scheduler, not kube CronJobs: a
local JSON store fired by the Hermes ticker, delivering into chats or
kanban. This skill owns the conventions for creating, renaming, and
auditing jobs so the fleet stays legible and idempotent.

## When to Use

- Creating or editing a scheduled job (`hermes cron` / `cronjob_manage`).
- Renaming or re-shaping an existing job's prompt.
- Converting a manual routine into a scheduled producer.
- Auditing the fleet for drift: names, toolsets, continuity, dead one-shots.
- Debugging a watchdog job that stopped reporting.

Don't use for: kube CronJobs in the cluster (that is the
`sks-audit-cronjob-health` audit surface, reachable from a sweep step).

## The Store and the Tool

- Store: `~/.hermes/cron/jobs.json`. Read it with python for full
  fields; `hermes cron list` shows the summary.
- Mutations: the `cronjob_manage` tool, actions `create`, `update`,
  `remove` keyed by `job_id`. Batched `tool_call` entries must each
  carry `"name": "cronjob_manage"`, and local tools cannot be batched
  into one call — one entry per invocation.
- The `hermes cron edit` CLI has no `--toolsets` flag.
  `enabled_toolsets` and `continuity` are store-supported but only
  reachable through `cronjob_manage` `update`.
- `no_agent: true` jobs ignore prompt and skills entirely; their
  script's stdout is delivered verbatim, and EMPTY stdout sends
  nothing at all (the watchdog contract).

## Naming

Every recurring job is `<frequency>-<verb>-<subject>`:

- `daily-sweep-github`, `daily-triage-github`, `daily-sync-org-docs`
- `daily-audit-fleet-health`, `weekly-audit-fleet-efficiency`
- `daily-watch-storage-zombies`, `monthly-audit-sdlc-efficiency`

Verb first, subject second; the verb names the action the run takes.
Renames are cheap: `cronjob_manage update` with the new `name` only.

**Idempotency key prefixes are frozen across renames.** Prompts embed
keys like `cron:daily-github-notification-sweep:<unit>`; renaming the
job does NOT rewrite them, and must not — existing kanban cards dedupe
on the old prefix. Never "fix" a key prefix after a rename; you would
spawn twin cards.

## Agent Jobs: Prompt and Producer Contract

Every agent job carries the same three-part prompt:

1. Intro naming the surface (one or two lines, matching the job name).

2. Numbered steps enumerating concrete work units, each with unit
   identity defined (`<job or object id> plus drift kind`).

3. The kanban-first block: enumerate, then enqueue one card per unit:

   ```text
   hermes kanban create '<title>' \
     --body '<id, drift found, one-line fix>' \
     --assignee default --skill sks-curate --priority 55 \
     --created-by cron \
     --idempotency-key 'cron:<job-name>:<unit identity>' --json
   ```

   The key derives from the unit's stable identity so re-sweeps dedupe
   instead of spawning twins. Close the run by delivering counts:
   units found, cards created, cards deduped.

Standard agent config: `continuity: true` and the core seven toolsets
`terminal, file, web, browser, code_execution, skills, kanban`.
Skip vision/tts/image_gen and friends — token burn, no producer value.

Sweep jobs are read-only: never edit, pause, or remove a job inline;
enumeration only. Audits that file findings follow their audit skill.

## Watchdog Jobs: no_agent Scripts

The wrapper delivers only exceptions: green days exit silently, new
findings print and cron delivers verbatim.

- Resolve the python at run time. A `/nix/store/<hash>-env/bin/python3`
  path dies at the next rebuild (the store path gets GC'd) and the job
  rots with rc=127. Resolve from the running hermes binary instead:

  ```bash
  PY="$(dirname "$(dirname "$(readlink -f "$(command -v hermes)" \
    2>/dev/null)" 2>/dev/null)")/bin/python3"
  [ -x "$PY" ] || PY="$(command -v python3 || true)"
  ```

- The failure branch must report even when output is non-empty. A
  missing interpreter produces an error message, not empty output;
  a wrapper that only reports "no output" turns every failure into
  silence. Distinguish real findings (line marker) from failures, and
  print the tail of either stdout or stderr on failure.

- Filter known-parked husks by exact name so only NEW findings page.

- Exit 0 from the wrapper; let the printed text be the delivery.

## Pitfalls

- **Conflating the two cron worlds.** Hermes cron jobs live in
  `jobs.json`; kube CronJobs live in the cluster. A sweep may cover
  both, but each surface keeps its own tooling and its own unit identity.
- **Checkout paths inside scripts.** Sweep scripts that reference a
  git checkout by absolute path break when the checkout moves or a
  rebuild prunes the tree. Resolve the current checkout at run time.
- **Guessing job ids.** Always read `jobs.json` for the exact id
  before an `update`/`remove`; a typo'd id either 404s or — worse —
  hits a sibling job.
- **Batching `cronjob_manage`.** Local tools take exactly one call
  entry; batching 14 renames into one `tool_call` is rejected. Fire
  them as separate invocations in one message instead.
- **HTTP 402 Insufficient Balance** on a run is provider-side billing,
  not a job bug; the job re-fires on its next schedule. Say so and move on.
- **Paused-without-reason jobs.** `enabled: false` with a null
  `paused_reason` is drift worth a card; the daily cron sweep owns it.
- **One-shot cleanup.** A job whose `repeat` has completed and whose
  schedule has passed is dead weight: remove it, and remove any draft
  directories it left in the skills repo.

## Verification

After any mutation, read the store back and confirm the exact fields:

```python
import json
jobs = json.load(open('/var/lib/hermes/.hermes/cron/jobs.json'))
if isinstance(jobs, dict): jobs = jobs.get('jobs', jobs)
for j in sorted(jobs, key=lambda x: x.get('name') or ''):
    print(j['id'], j.get('name'), j.get('enabled_toolsets'), j.get('continuity'))
```

- Rename: the new name appears and the id is unchanged.
- Toolset/continuity change: `enabled_toolsets` lists the core seven,
  `continuity` is true — the CLI response body is the readback, but
  confirm the field actually flipped.
- Watchdog fix: run the wrapper by hand once; a healthy fleet stays
  silent, and a forced failure (bad python path) must print the FAILED
  line, not exit quietly.
- Removal: the id is gone from the store and the roster count drops by one.
