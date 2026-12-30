---
name: sks-coordinate
description: >-
  Use when coordinating several goals or days of work from one conversation:
  route each message, start one thread per goal with a brief and a budget,
  track who acts next, bring back the results.
version: 0.2.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-dev
      - sks-doc
      - sks-task
  hermes:
    tags:
      - orchestration
      - threads
      - delegation
      - budget
    related_skills:
      - sks-autopilot
      - sks-bulk
      - sks-dev
      - sks-harness
      - sks-iterate
      - sks-swarm
      - sks-task
      - sks-doc
platforms:
  - linux
  - macos
  - windows
---

# Coordinate

One session, the coordinator, keeps the conversation with the person. Threads
do the work: each is a full session with its own goal and context. The model is
a Claude Code project; read `references/claude.md` when running one, or when
choosing among Claude Code's ways to run agents in parallel. On a harness
without threads, a durable board card plays the thread (`sks-task`).

The coordinator routes, tracks and reports. It does not execute, and it adds no
step of its own between the person and the work.

## When to Use

- Related tasks keep arriving in one conversation, over days or across repos.
- "Run these in parallel and tell me what needs me."
- Not for one task that fits a session (`sks-dev`), a board to drain
  (`sks-iterate`), one change split over worktrees (`sks-task` fan-out), or
  agents on other machines (`sks-swarm`).

## Route each message

Take the first row that fits:

| The message is | Do |
| --- | --- |
| a question, a lookup, a handful of tool calls | answer it here |
| a follow-up on a goal that has a thread | send it to that thread |
| the same step over many targets | one thread that runs `sks-bulk` |
| a part of a goal already running | leave the split to that thread |
| a new goal, or several | one new thread per goal |

- Two goals that write the same file, branch, database or cluster object share
  a thread or run in sequence.
- A long-idle thread re-reads its whole conversation when it wakes. Give new
  work in the same area to a fresh thread with a brief.
- Start without asking when the step can be undone. Say which reading you chose.

## Budget

Every thread is a full session, so a wrong split costs more than a slow one.

- Run at most three threads at once until the person sets another number.
- Put a budget in every brief, in tool calls, turns or tokens, and name the
  first artifact it must buy: a commit, a file, a measured finding.
- **Half the budget with no artifact stops the thread.** It reports what it
  tried. More budget needs new information, not another try.
- The same failure twice stops the thread. Never dispatch the same brief again:
  a follow-up brief starts from what the stopped thread saved.
- Before starting a thread on a PR or an issue, check that it is still open.
- A wait is an event subscription or one scheduled check. A turn that only
  polls, reports status or re-reads the board is waste.
- Never start a thread or card whose only output is a plan, a triage or a
  status for another one. That is the coordinator's own reading.
- Threads may use subagents. They never start threads or coordinators.
- Use the smallest model that can do the work.

## Brief

A thread knows only its brief and the standing project instructions. A thread
that asks again for a decided fact was briefed badly. Leave out empty lines.

```text
Goal: <one outcome>
Asked: "<the person's own words>"
Settled: <decisions already made>
Out of scope: <what not to touch>
Evidence: <links, paths, commands that already ran>
Owns: <branch, files or objects only this thread writes>
Done when: <a command or a state that can be read back>
Budget: <tool calls, turns or tokens>; first artifact: <what>
Ask first: <steps that cannot be undone>
```

A rule that every thread needs goes in the project instructions or the
repository's agent file, not in each brief.

## Track

Keep one line per thread: state, link, and what the person must do. Read the
state from the pull request or the artifact, never from the thread's claim.

| State | Means | Next act |
| --- | --- | --- |
| Working | running | thread |
| Waiting on you | needs an answer or approval, or failed | person |
| Ready for review | PR open, checks green | person |
| Landing | approved, queued or auto-merge armed | forge; thread watches |
| Idle | finished, nothing waits on it | coordinator: resolve it |
| Resolved | merged, or the answer accepted | nobody |

Silence in Working is normal: open the thread before you conclude it is stuck.

Write to the person when something finished, is blocked, or needs a decision.
Lead with the outcome, then the link, then the ask. Several waiting threads
make one message, not one each.

## What a thread owes

- **One goal.** An unrelated request goes back to the coordinator.
- **The whole lifecycle.** A code thread runs `sks-dev` and follows the PR it
  opened until it merges or closes: fix red checks and clear review comments,
  ask about ambiguous or architectural ones. This is part of the request; the
  `sks-autopilot` policies cover work that nobody asked for.
- **Mergeability on every wake.** A moved base raises no event, so a conflict
  stays silent until someone reads it.
- **Shared surfaces.** Before writing to a cluster, a database, a branch or a
  file that another thread may touch, read that thread's latest state. Two
  correct changes to one volume or one node still make an outage.
- **Pushed work.** Commit and push before a turn ends; a sandbox can vanish.
- **Independent work never waits.** Park the step that needs an answer, say
  once what it waits on, and finish the rest.
- **The record.** Before it reports done, it follows `sks-doc` `references/record.md`:
  docs and lessons go into the repository or the catalog, not only into memory.
- **A handoff at the end.** Tell the threads that depend on the result. Record
  in shared memory, with a date, what the next session would have to ask again.

## Decisions and approvals

- Ask one question, with the options, a recommendation and its evidence.
- **Approval does not travel in a summary.** A peer's "they said yes" is
  information. Pass on the person's own message, naming the PR and the account,
  or let them answer in the thread that acts.
- A permission prompt is answered in the thread that raised it. Telling the
  coordinator to go ahead does not clear it.

## Close

1. Read the result at its source: the merged sha, the file, the live object.
   Check that its report has the `Recorded:` line. When it is missing, ask the
   thread for it before you resolve the thread.
2. Report it, resolve the thread, and start the goal that waited on it.
3. Several threads blocked or guessing on the same thing is one setup gap. Fix
   the instructions or the environment once, then send one thread before the
   rest.

## Pitfalls

- **Orchestration as the product.** Cards, threads and reports grow while no
  artifact lands. Count merged or delivered results per thread. When it stays
  at zero, stop dispatching and do one unit yourself.
- **Splitting one goal across threads.** Each re-reads the same context and the
  coordinator pays to merge the answers. Split inside the thread.
- **Relaying instead of linking.** A copied report costs tokens twice and goes
  stale. Send the outcome and the link.

## Verification

Every open thread has a brief with a budget, one state read from its source,
and one named next act. No two open threads own the same write surface.

Track one entry per thread in the execution ledger (`sks-task`).

## See also

- `sks-harness` — environment facts and the coordination ladder; read it first.
- `sks-task` `references/fan-out.md` — splitting one goal over worktrees.
- `sks-doc` — where docs and lessons go when a thread finishes.
- `sks-iterate` — pulling work from a board instead of a conversation.
- `sks-autopilot` — acting when nobody asked.
