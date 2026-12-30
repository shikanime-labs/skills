---
name: sks-autopilot
description: >-
  Use when enabling or running unattended repo automation — auto-opening
  PRs, auto-fixing PR checks and reviews, archiving sessions after PR
  merge or close — on any harness.
version: 0.2.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-converge
      - sks-doc
      - sks-gc
      - sks-pr
      - sks-review
      - sks-schedule
  hermes:
    tags:
      - automation
      - autopilot
      - pull-requests
      - sessions
    related_skills:
      - sks-pr
      - sks-review
      - sks-gc
      - sks-schedule
      - sks-harness
      - sks-converge
      - sks-doc
platforms:
  - linux
  - macos
  - windows
---

# Unattended Repo Automation

The policy layer for acting without a prompt. Three policies govern
when the agent opens PRs, fixes them, and archives sessions on its
own: **auto-pr**, **auto-fix**, **auto-archive**. The actions stay
with their owners — `sks-pr` opens, `sks-review` and `sks-converge`
fix, `sks-gc` reclaims — this skill owns only the timing rule: when
the agent acts without anyone asking.

Two consumption modes, one contract. The owning skills consult this
skill by default whenever a run has no operator prompt; the operator
enables, disables, and audits policies here. A consultation uses this
skill fully — the whole policy contract, never a picked section — and
this skill's per-harness mechanism references stay internal to it.

## When to Use

- "Turn on auto-fix for this repo." / "Enable auto-PR for the fleet."
- Setting up unattended automation for repos on any harness.
- Auditing automation drift: which policies are on, at what scope,
  and whether the triggers still match.
- A scheduled run asking whether it is allowed to open, fix, or
  archive.

Don't use for: opening a PR when the operator asked for the work —
that is `sks-pr`; the fix loop itself — `sks-review`; workspace
reclamation — `sks-gc`. This skill decides only when those run
without a prompt.

## The three policies

All three default to **off**. A policy is on only where the operator
turned it on, and the turn is recorded where the harness keeps it —
never assumed from a job's existence alone.

### auto-pr — open pull requests automatically

When a work unit completes and its gates pass, open the PR without
being asked. Fires only in unattended contexts — scheduled jobs,
background tasks, headless runs. In an interactive session the
operator drives, and the PR opens through `sks-pr` when the workflow
calls for it, as it always has. The PR opens as a draft with the
issue linked, per `sks-pr`.

### auto-fix — push fixes and post comments on the operator's behalf

Watch open PRs for failing checks and review feedback, then push
fixes and post comments as the operator's agent account. The fleet
default is off, but a project may opt in on its own — per-project on
while the global switch is off is a valid state, not drift. Pushes
run pinned to the agent account per `sks-harness`
`references/worktree.md`; comments never
impersonate a human reviewer.

### auto-archive — archive sessions after PR merge or close

When the PR a session produced merges or closes, archive the session
and reclaim its workspace. Destructive: it can delete files Git does
not track. The `sks-gc` hard rules are absolute here — dry-run first,
never forget a dirty workspace, report untracked and dirty state
instead of deleting it. A policy that forces cleanup past those
rules is a bug, not a feature.

## Where the policy state lives

- Where the harness's managed surface exposes these toggles natively,
  those settings are the record: read them, honor them, never shadow
  them with a second copy in a job.
- Otherwise the scheduler roster is the record: a policy is on for a
  scope exactly when a scheduled job scoped to it exists. Enabling
  creates the scoped job; disabling removes it; auditing reads the
  roster back. `sks-schedule` owns the job shape.

## Procedure

Track the work in the execution ledger: one entry per policy and scope, marked
complete only when the read-back confirms the state, and marked skipped with a
reason when the harness degrades a mechanism (`sks-task`).

1. Resolve the harness and read this skill's `references/<harness>.md`
   for the mechanism: the native toggle where one exists, the trigger
   wiring otherwise.

2. Confirm the request against the policy defaults above. A per-
   project auto-fix opt-in is valid while the fleet default stays
   off; an auto-archive request never weakens the `sks-gc` guards.

3. Wire the trigger on the scheduler surface — `sks-schedule` owns
   the job naming, the idempotency key, and the read-back — or flip
   the native toggle where the harness has one. The job prompt names
   its policy and scope and routes the action to the owning skill; it
   never restates the owning skill's procedure.

4. Read the state back: the roster lists the job with the policy and
   scope, or the native toggle reads on. Completes when the read-back
   shows the state the operator asked for.

5. Write the closing step into the job prompt: every run that opened, fixed or
   archived something ends with `sks-doc` `references/record.md`. Nobody was there
   to see what it learned. auto-archive waits for it, because the session is
   the only other copy.

6. Audit: enumerate the roster and every native toggle; for each
   entry, confirm the policy is still wanted at that scope. A job
   whose policy the operator turned off is drift — remove it and
   record the removal.

## Pitfalls

- **Autopilot in an interactive session.** Opening or fixing without
  a prompt while the operator is driving violates the unattended
  rule: the policies fire from jobs and background runs only.
- **Forced archive.** Auto-archive that deletes untracked or dirty
  state destroys WIP the `sks-gc` guards exist to protect. Report,
  never force.
- **Shadow state.** A cron job duplicating a native toggle creates
  two sources of truth that drift apart. Where the harness has a
  native toggle, it is the record.
- **Wrong push actor.** An auto-fix push that runs as the wrong
  account breaks the push-actor gate on approval. Pin the identity
  per `sks-harness` `references/worktree.md`.
- **Restating owners.** A policy job that carries the PR or fix
  procedure inline becomes a second dialect of `sks-pr`/`sks-review`.
  The job prompt routes to the owner.

## Verification

- Enable: the roster read-back or native toggle shows the policy on
  for the exact scope asked for.
- A hand-run of an off policy stays silent — no PR, no push, no
  archive — the same silence contract as a watchdog.
- Audit: every roster entry maps to a policy and a scope the operator
  still wants; orphans are removed and recorded.

## See also

- `sks-harness` — the harness surfaces and the mapping table that
  routes the harness in use; read it first.
- `sks-pr` — opens the PRs auto-pr fires, and carries the ready gate for the
  draft-to-ready flip.
- `sks-review`, `sks-converge` — the fix loop auto-fix fires.
- `sks-gc` — the reclamation and its hard rules auto-archive rides.
- `sks-schedule` — the trigger jobs and their roster mechanics.
- `sks-doc` — docs and lessons, recorded at the end of each run.
- This skill's harness references — `references/hermes.md`,
  `references/vibe.md`, `references/dsh.md`, and `references/claude.md`:
  the per-harness mechanism for each policy.
