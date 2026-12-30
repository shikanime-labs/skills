---
name: sks-continuity
description: >-
  Use when writing or reviewing a continuity or disaster recovery plan (PCA,
  PRA, BCP, DRP), setting RTO and RPO, preparing a restore test, or debriefing
  an outage.
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-doc
      - sks-issue
  hermes:
    tags:
      - continuity
      - disaster-recovery
      - backup
      - rto
      - rpo
    related_skills:
      - sks-doc
      - sks-issue
      - sks-investigate
      - sks-maintenance
platforms:
  - linux
  - macos
  - windows
---

# Continuity Planning

A plan says what must keep running, how fast the rest comes back, how much may
be lost, and what proves it. This skill makes and tests the plan. The commands
that restore something live in the repository that runs it, in a skill whose name
ends in `recovery`. To find a cause, use `sks-investigate`.

Read `references/shikanime.md` when the plan covers a shikanime org.

## Two limits

- **Look, then ask.** Reading needs no approval. A restore, a failover, a
  shutdown or a deletion needs a yes that names the target, the time and what
  stops, even in a test and even when a plan calls for it.
- **Split public from private.** Untested restores, single copies, where keys
  are, bucket names, addresses and incident details help an attacker. In a public
  repository or site, write the method, the targets and the order. Put the rest
  in a private document, and tell the user what you left out.

## Write or review a plan

1. **List what people need, not what runs.** For each service: who misses it
   first, what they do meanwhile, and which data exists nowhere else. Data that
   can be found or built again needs no backup, if rebuilding it fits the time
   the service may be down or the owner accepts the wait. Count that time in
   the plan.

2. **Read what the copies give today.** Take it from the live jobs and their last
   success, not from the documentation: how often, how many are kept, where, who
   can delete them, and whether one was ever restored. A schedule is not a
   backup.

3. **Propose RTO and RPO per group of services.** An RPO shorter than the time
   between two copies is a wish: change the job or the number. For the RTO, add
   up the steps, with the download of the data at the real line speed. Mark all
   of them as proposals until the owner accepts them.

4. **Draw what depends on what, and look for loops.** The usual one: the keys
   that open the backups are kept by a service that needs the backups. Also look
   at names, sign-in, the code forge, the package cache, and the alerts that
   report the outage. Break each loop with a copy outside that opens without any
   service.

5. **Go through the scenarios.** One machine, one disk, the control plane, a bad
   change or deletion, a stolen key, power and network, the whole site, each
   provider. Score how likely and how bad. For each that matters: what carries
   on by itself, and what to do. A second copy doesn't help against a deletion,
   and a backup that the stolen key can delete doesn't help against an attacker.

6. **Write the order of recovery.** Keys, code, machines and network, cluster,
   storage, data, access, then the services. Data comes before the app that
   writes to it.

7. **Say who decides,** how the person learns of the outage when the usual alerts
   are down, and when the plan is read again: yearly, and after each change of
   provider, storage or sign-in.

8. **Write it down per `sks-doc`.** One page for the strategy, one guide for the
   day it happens, and the commands in the `recovery` skills. The guide must be
   readable when the site is down.

## Prepare and run an exercise

Go from harmless to disruptive, and start with what was never tried: talk it
through, restore one copy beside the live one, then switch over.

1. Write the scenario, what counts as success, what stops the exercise and the
   way back. Get the yes.
2. Isolate the restored copy: a new name, no writes to the live backups, no
   membership in the live cluster, no messages to people.
3. Follow the written steps to the letter. Each detour is a mistake in the plan:
   note it.
4. Measure how long it took and how old the newest data was. Compare the content,
   not only the status.
5. Remove what the test created, after listing it.

## Debrief

After an exercise or a real outage, while it is fresh:

1. Write the timeline: noticed, decided, restored, checked. No blame.
2. Compare the measured time and loss with the targets.
3. Open one issue per improvement per `sks-issue`, without the private details.
4. Correct the plan and the `recovery` skill in the same week, per `sks-doc`
   `references/record.md`.
5. Name the next exercise, its date and its service.

## Report

```text
Scope: <services or scenario>
Targets: <group: RTO, RPO, proposed or accepted>
Measured: <time, loss, date> or "never tested"
Gaps: <most serious first, each with what closes it>
Decisions needed: <what only the owner can choose>
Left out of public pages: <what, and where it is>
```

## Pitfalls

- **Two copies in one place are one copy** against fire, theft or a stolen login.
  Count places and accounts, not files.
- **A backup that nobody restored** counts as "never tested" in the report, never
  as "covered".
- **A short retention hides a slow mistake.** Compare how long copies are kept
  with how late a deletion is usually noticed.
- **Numbers from a course or a vendor are not targets.** They show orders of
  size. The target comes from who misses the service.
- **The last person who knows the steps may be away.** Test with somebody else,
  or with an agent that has only the written steps.
