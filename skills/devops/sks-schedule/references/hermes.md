# Hermes Cron Mechanics

Read this file when running `sks-schedule` against the Hermes
harness: the cron store shape, the `cronjob_manage` mutation rules,
and the drift pitfalls behind the routed pointers in `SKILL.md` and
its references. It maps primitive surfaces (e) scheduler and (f)
operator surface. The generic toolset — CLI summary read-back,
kanban-first card shape — lives in `sks-context`
`references/hermes.md`.

## (e) Scheduler

### Store and reads

- The store is one `jobs.json` roster keyed by immutable ids; read it
  with python for full fields:

```python
import json
jobs = json.load(open('/var/lib/hermes/.hermes/cron/jobs.json'))
if isinstance(jobs, dict): jobs = jobs.get('jobs', jobs)
for j in sorted(jobs, key=lambda x: x.get('name') or ''):
    print(j['id'], j.get('name'), j.get('enabled_toolsets'),
          j.get('continuity'))
```

### Mutations

- The `cronjob_manage` tool, actions `create`, `update`, `remove`,
  keyed by `job_id`; a one-shot sets `schedule` to the wakeup time,
  and a recurring job carries its interval.
- Renames: `cronjob_manage` `update` is the rename mechanism — the
  new `name` only; the id and the prompt are unchanged.
- `enabled_toolsets` and `continuity` are store-supported but only
  reachable through `cronjob_manage` `update`.
- Batching rule: batched `tool_call` entries must each carry `"name":
  "cronjob_manage"`, and local tools cannot be batched into one call
  — one entry per invocation; 14 renames fire as 14 invocations in
  one message.
- Producer config: continuity on and the core seven toolsets —
  `terminal`, `file`, `web`, `browser`, `code_execution`, `skills`,
  `kanban`; the store lists them under `enabled_toolsets`. Skip
  vision, tts, image_gen and friends — token burn, no producer value.
- Delivery targets: `origin` lands the run's output in the origin
  chat; `local` hides runs from chat — exception, not the default.
- Execution fields: `no_agent: true` jobs ignore prompt and skills
  entirely; the script's stdout is delivered verbatim, and empty
  stdout sends nothing at all — that silence is the watchdog
  contract. `enabled: false` with a null `paused_reason` is drift
  worth a card; the daily cron sweep owns it.

### Drift pitfalls

- **The continuity-shape pitfall.** Current builds persist continuity as
  `context_from: ['self']` and carry no `continuity` key at all,
  while the `cronjob_manage` response still echoes
  `"continuity": true`. Verify against `context_from == ['self']` on
  the raw store — a guard asserting `continuity is true` fails on a
  correct config. Pass `continuity: true` to create/update as before;
  the tool translates.
- **Two cron worlds pitfall.** Hermes cron jobs live in `jobs.json`; a kube
  CronJob lives in the cluster. A sweep may cover both, but each
  surface keeps its own tooling and its own unit identity — a kube
  CronJob never reads or writes `jobs.json`.

## (f) Operator surface

- Read paths: `~/.hermes/cron/jobs.json` in the home layout;
  `/var/lib/hermes/.hermes/cron/jobs.json` from a session shell.
