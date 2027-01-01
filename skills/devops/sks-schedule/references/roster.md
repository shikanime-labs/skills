# Roster Layout

Read this file before adding a job next to existing ones, and when a fleet
of jobs runs late, costs too much, or reports the same thing twice. It decides
how often a job runs, when, and whether it should exist.

## Should it be a job

1. **It happens once.** Use a one-shot, or keep it in the thread that owns
   it. A recurring job for a single check is dead weight after its first run.
2. **A webhook already delivers it.** The job covers only what the event
   can miss.
3. **An existing job reads the same surface.** Add a step to that job. Two
   jobs that page through the same organization pay for the same reading
   twice and card the same unit twice.
4. **A script can decide it.** Use a script-only job.
5. **We wait on someone else's pull request, issue or release.** Add it to the
   one weekly upstream watch, with its link and why we wait, and take it
   out once it merged or closed. One job per link is too many.

## How often

Ask what it costs to learn of a finding one period later, never how often
the job could run.

| A late finding | Frequency |
| --- | --- |
| breaks something or blocks a person | daily |
| only adds to a backlog: old branches, docs drift, updates, catalog checks | weekly |
| changes a plan: cost, sizing, model choice, process metrics | monthly |

Move a job one row down when its last runs found nothing or only repeated
known units.

## When

1. List the run time of each job's last runs, then leave that much room
   before the next heavy one. Starts close together only queue, because the
   scheduler runs a few jobs at once.
2. Order jobs by what they feed: triage before the sweep that picks up
   triaged issues.
3. Put the weekly and monthly jobs on different days or hours from each
   other.
4. Keep agent jobs out of the providers' double-price hours. Those are fixed
   in UTC, so give such a job a UTC schedule, and a local time zone only when
   a person reads it at a set hour.
5. Read the next run back after a schedule change. A job moved to a later
   hour of today can run again today.

## What an unattended run may do

Hermes refuses risky commands and remote writes in a run nobody watches,
such as a merge, a `gh api` write or a push to `main`. The run can still
end as `ok`.

- Write the prompt for what is allowed: a job that may not merge lists what
  is ready, with links.
- When a write is refused, the run counts it, says so in its report and goes
  on. It never looks for another way.
- Lifting a refusal is the operator's decision, for one action at a time.
  Prefer a `command_allowlist` entry for a single fixed command. It must
  match the whole command, so a loop or `&&` stays refused, and a `*` lets
  extra options through.
- Hermes doesn't look inside scripts, so a script that writes goes past the
  refusal. Use one only when the operator said yes to that script, knowing
  this. Fix its one action and target in it, and let it take no arguments.
- Don't set `approvals.cron_mode` to `approve`: it opens every command in
  every job.

## Procedure

1. Write down every job on every host: schedule, time zone, state, minutes,
   tokens, what it found, and refusals in its output. The saved status alone
   proves nothing.
2. Give each job one call: keep, merge, less often, fix, delete.
3. Show the operator the current and proposed roster with times. Deleting a
   job and changing its frequency need their yes.
4. Copy each `jobs.json` next to itself first. Merge by extending the job
   that stays, read it back, and only then remove the other one.
5. Rename a job whose frequency changed, and keep the idempotency prefix in
   its prompt.
6. Check that each skill a job names is still installed, and that each path in
   its prompt and script exists.

Completes when every host's store reads back as the approved roster, with
the next run of each job.
