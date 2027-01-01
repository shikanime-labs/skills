# Automata Cron Sweep: Card Flow, Script Bugs, Backlog

The recurring GitHub cleanup cron for `shikanime-labs` / `shikanime-studio` /
`cloud-pi-native`. A cron run is READ-ONLY classify/enumerate only: it
never deletes or mutates anything itself. Deletion belongs to the kanban
cards the enumeration enqueues, which run `sks-gc` under its hard rules.
This file holds that handoff, the retired pattern it replaces, and the
standing backlog.

## Cron flow: enumerate, enqueue, let the cards delete

1. **Enumerate (the cron, read-only).** Classify every non-default
   branch on pushable non-archived repos and emit one residue unit per
   repo + branch/PR. Report the units as a dry-run. The run writes no
   state file, fires no delete, and closes no PR.
2. **Enqueue one kanban card per unit** (`kanban_create`) with
   idempotency key
   `cron:daily-github-cleanup:<repo>:<branch name or PR number>`,
   assignee `default`, skill `sks-gc`. The key is the dedup handle:
   enumerating the same unit again returns the existing card, never a
   second one.
3. **Delete pass: the cards only.** The delete pass belongs exclusively
   to those enqueued cards and their assignees. A card re-checks the
   `sks-gc` guards fresh, then applies: dry-run first, never a protected
   branch, never an open-PR branch (head or base), never a branch
   younger than 7 days. The reads and the delete commands live in
   `references/github.md`.

## Retired: the carry-over delete queue

The `~/.hermes/gc-state/pending_delete.tsv` carry-over queue is RETIRED,
with the classify-then-apply split it served. That split let a cron run
re-validate a stored queue on a later day and delete inline — the
2026-12-08 incident. No cron run reads, writes, merges into, or applies
that queue, and no future run revives it under another name: a kanban
card is the only carrier of a pending deletion, and the board is its
state.

## classify.py open-PR guard bugs (fixed 2026-11-17 in gc1117 copy)

Two compounding bugs made classify emit DELETE for renovate branches with
a live OPEN PR (dashboards renovate/lock-file-maintenance: DELETE
pr-merged#31 while #86 was OPEN; only the apply re-check saved it):

1. `gh pr list --json headRefName,headRefNumber` — `headRefNumber` is NOT
   a valid field; gh exits non-zero, the open-heads map silently stays
   EMPTY, and every open-PR guard falls through. Use
   `--json headRefName,number`.
2. In the `--state all` fallback the MERGED check ran BEFORE the OPEN
   check, so merged+reopened heads classified as DELETE. OPEN must be
   checked first.

Any future classify rewrite: copy the gc1117/gc1116-fixed ordering, and
treat a non-zero rc from the open-PR listing as a repo-level SCANERR
(retry or fail the repo), never as "no open PRs".

## Historical: merge_pending had to subtract same-day deletions

Context for the retired queue, kept for the lesson. When classify and
apply ran in the SAME cron pass, `pending_new.tsv` re-included the
branches apply had just deleted, so `merge_pending` had to subtract every
`DELETED`/`ALREADY-GONE` line from the day's apply log before merging the
new classify output; without the subtraction the next apply wasted a pass
on ALREADY-GONE lines (2026-11-18: 46 new − 19 deleted = 27 real new
candidates; merged file 33 lines). The lesson outlives the queue: a pass
that classifies and applies together never re-feeds its own deletions
into its next input.

## Known blocked backlog (re-check each run)

Live delete-queue state lives on the enqueued cards, never in this file.
Standing facts:

- ghstack `gh/*` branches on websites were fully deleted 2026-11-16; no
  `gh/*` backlog remains there.
- Local git worktrees (`git worktree add`): tracked in
  `pending_local_dirs.tsv`, dry-run one day before
  `git worktree remove`. Closed-unmerged worktrees wait the 30d rule
  before removal; dirty ones stay report-only.
