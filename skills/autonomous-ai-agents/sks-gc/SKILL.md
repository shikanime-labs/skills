---
name: sks-gc
description: >-
  Use when reclaiming resources leaked by agent workflows: dangling git
  branches, skill-created worktrees, leftover working-copy dirs, stale merged
  branches, and branch-cleanup cron on automata.
version: 0.7.3
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-sweep
  hermes:
    tags:
      - git
      - gc
      - cleanup
      - worktrees
      - branches
      - github
    related_skills:
      - sks-task
      - sks-dev
      - sks-land
      - sks-harness
      - sks-autopilot
      - sks-sweep
platforms:
  - linux
  - macos
  - windows
---

# Worktree Garbage Collection

Reclaim resources leaked by agent workflows: git branches with no open PR and
not on `main`, git worktrees the skills created (`<repo>.<unit>`,
`<repo>.fix`), the sibling working-copy directories they leave on disk, and
stale fully-merged branches on GitHub remotes. Destructive — always dry-run
first. Automation runs start in `sks-autopilot`, whose auto-archive policy
gates post-merge-or-close reclamation and loads this skill.

## Available script

- `scripts/discover.py [REPO_DIR]` — print every GC candidate: dangling
  branches (not trunk, no open PR) and skill worktrees with a clean/dirty
  guard per worktree. Dry-run only; never deletes or removes. Run it first,
  review the list, then apply manually (steps 2–4).

## When to Use

- After a finished or stalled `sks-task` fan-out or `sks-dev`
  isolation pass: worktrees and branches pile up.
- "Clean up my dangling branches / orphan git worktrees."
- "Delete the merged branches on GitHub" — the org-wide remote-branch sweep.
- The daily GitHub cleanup cron for `shikanime-labs` / `shikanime-studio` /
  `cloud-pi-native` — the full cron procedure and the current blocked
  backlog live in `references/cron-sweep.md`.
- Periodic hygiene on a repo worked across many parallel streams.
- The agent's accumulated config surface — skills, memory, hooks,
  permission entries, MCP servers, scheduled jobs, caches — has grown
  redundant, stale, or orphaned: see `## Config surface` below.
- A Longhorn disk reports DiskPressure, or the runtime host needs a disk
  sweep — not this skill: see
  `sks-audit` `references/host-health.md` for the
  disk-cleanup remediation (it never touches git or worktree state).

## Hard rules

- **Dry-run first.** Print every candidate; never delete on the same pass
  that discovers it. Require an explicit apply step after review.
- **Never drop `main` / `trunk` / `master`** or a branch with an OPEN PR.
- **Never remove a worktree with uncommitted changes.** Skip it and report —
  losing WIP is data loss. Dirty local checkouts get the same treatment:
  surface them report-only, never clean them.
- **Never delete a remote branch with an open PR, a recent push (< 7 days),
  or protected status.** Blocked candidates are listed and re-checked next
  run, never forced.
- Operate in the repo root — when operating in an org repo, read
  `sks-harness` `references/shikanime.md` for the canonical checkout location. The
  canonical checkout (named after the repo, no unit suffix) is NEVER a
  candidate.

## Procedure

Track the sweep in the execution ledger: one entry per reclaim class
(worktrees, dangling branches, remote branches, scratch), marked complete only
when verification shows the class reclaimed, and marked skipped when the host
makes a class a no-op — the ledger is the execution record; status prose only
reports outcomes. Read `sks-task` for the ledger toolset of the harness in use.

On automata, parallel streams use `git worktree add`; local cleanup is
`git worktree remove` for merged worktrees, dry-run one day before removal.

1. **Discover** — run the dry-run scanner, review its output:

   ```bash
   cd "$(git rev-parse --show-toplevel)"   # or the repo root; see
                                           # sks-harness for the canonical
                                           # checkout location
   <skill-dir>/scripts/discover.py   # scripts/ resolves against the
                                           # skill dir, not the target repo
   ```

   The script lists `== stale branches ==` (names only; trunk, merged, and
   open-PR branches already excluded) and `== skill worktrees ==`
   (`CLEAN <name> <path>` vs `DIRTY <name> <path>`).

2. **Apply** (only after review) — remove worktrees and delete dangling
   branches:

   ```bash
   git worktree remove <path>           # already confirmed clean
   git branch -D <dangling...>          # worktree branches free after removal
   ```

3. **Prune remote-tracking branches no longer on origin** (safe, built-in):

   ```bash
   git fetch --prune origin
   ```

4. **Verify.**

   ```bash
   git worktree list && git branch -a
   # open PRs still listed: the read lives in references/github.md
   ```

5. **GitHub remote-branch sweep** (when the target is merged remote branches,
   not local git state). Every call this step names — the branch listing, the
   compare, the PR-history reads, the delete and the read-back — lives in
   `references/github.md`; read it when the step runs.

   A branch is stale when its head is an ancestor of the default branch (the
   compare and its status values are in `references/github.md`) or its PR is
   closed/merged. Never touch the default branch, protected branches,
   `release/*` tags, or ghstack role branches (`<prefix>/base|head|orig`) —
   gate ghstack branches on the stack PR: OPEN means blocked, MERGED means
   the head/base pair is deletable, CLOSED-unmerged follows the 30-day rule.
   Delete stale branches older than 7 days — the REST delete is in
   `references/github.md`, or after a depth-1 clone:

   ```bash
   git push origin --delete <branch>
   ```

   Branches of closed-but-unmerged PRs are deleted only after 30 days idle.

   Squash-merged branches report `diverged` in compare (squash rewrites the
   commit). Cross-check in this order before classifying — the queries live
   in `references/github.md`:

   1. The branch's own PR history — state MERGED means stale.
   2. The compare against the default — merged or behind means merged.
   3. The reverse compare — nothing ahead of the default means fully
      contained.

   Only then treat CLOSED (>30d) / no-PR per the rules above.

## What "resources from other skills" covers

- `sks-task` → one `git worktree add ../<repo>.<unit>` per stream and a
  branch + PR per link on `origin`.
- `sks-dev` → `git worktree add ../<repo>.fix` isolation dirs and
  `/tmp/wip*` scratch copies (the latter are manual — list, but never
  auto-`rm` without asking).
- Parallel-stream chains → branches on `origin`; cleared by deleting the
  branch plus `git fetch --prune` (step 3).

## Config surface

The agent's accumulated config — skills, memory files, hooks, permission
entries, MCP servers, scheduled jobs, caches — is garbage too, scanned
the same way with one absolute difference: deletion is never
autonomous. Scan per channel, because each accumulation type has its
own staleness signal; rank candidates by confidence (broken or orphaned
high, merely old low) and cap a run at ~20. Soft-delete first — rename
aside, then a dated trash dir, real deletion only on explicit ask — so
every removal keeps an undo path, and confirm each candidate one at a
time: a bulk "yes to all" defeats the design. Log the run — what was
touched, why, how to undo — and keep the log; age is a signal, not a
verdict. Run after big additions, not only on a calendar. The channel
table and scan commands are in `references/config-surface.md`.

## Pitfalls

- `git worktree remove` takes the on-disk directory with it — confirm the
  path is the sibling skill worktree, never the main checkout.
- A dirty worktree skipped by the guard means real WIP; surface it, do not
  force.
- **`stash@{N}` is positional and goes stale.** A stash index written on a
  card, a comment or a runbook names its entry for the instant it was read:
  any session's `git stash push` inserts a new `stash@{0}` and renumbers
  every older entry, so a later `git stash drop stash@{N}` can hit a
  sibling's unlanded work. Name a preserved stash on the card by its commit
  SHA. At apply time re-resolve the index with
  `git stash list --format='%gd %H'` and assert that the entry is the
  expected SHA — git refuses `git stash drop <sha>` with
  `is not a stash reference`, so the drop takes the index just resolved.
  Drop, then list again and confirm the sibling entries survive. A wrong
  drop is undone with `git stash store -m <msg> <sha>` while the commit is
  still in the object store. Pass the original subject as `<msg>`
  (`git log -1 --format=%s <sha>`); the entry returns as `stash@{0}`.
- **Give every preserved stash a second handle at the stash commit.** When
  preserving a dirty tree, create the handle in the same command as the push:
  `git stash push -m <msg> && git branch <name> refs/stash`. `refs/stash`
  names the entry just pushed only until the next push. The branch is what
  survives a drop, and `git stash apply <name>` restores from it. A branch
  at the base commit is not a handle on the preserved content. Without a
  second handle the stash entry is the only reference to the preserved work.
- Remote-tracking branches (`origin/...`) are cleared by
  `git fetch --prune origin` (step 3), not by branch deletion.
- The canonical checkout (bare repo name, no dot/`-fix`) is never a candidate;
  don't fold the trunk working copy into GC (paths per
  `sks-harness` `references/shikanime.md`).
- **Remote reads lie by omission.** Before classifying a remote branch, read
  `references/github.md`. It covers the per-repo default branch (an empty
  default compares everything against ""), the head date the branch list does
  not carry (so a recent-push guard never fires), the 250-commit compare cap,
  the 30-result PR listing, error bodies that parse as JSON, and the 404 that
  masks a missing permission.
- **Resolve a head's full PR history, not only its own PR.** Deleting a base
  branch auto-closes every open PR stacked on it; a closed head PR does not
  make the branch dead (both reads: `references/github.md`).
- **`cloud-pi-native` is pull-only** for the agent identity — the
  remote-branch sweep is stranded there: report, never retry per-repo;
  archived repos are out of scope. Access and scope facts:
  `references/shikanime.md`.
- **Auto-delete-on-merge is NOT universal.** It varies per repo, so expect a
  mix: `ALREADY-GONE` is success, not failure. Still re-validate each line's
  PR state before trusting it.
- **A dependency bot re-opens PRs on the same branch head.** A pending
  `pr-merged#N` line that re-validates as BLOCKED open-pr#M is kept, not
  forced; it resolves when the new PR merges (`references/github.md`).
- **Classification precedents (org sweep).** No-PR + diverged branches ⇒
  KEEP (unmerged work), NOT the noPR>7d delete rule — `push-*`,
  `sapling-pr-archive-*`, `refactor/*` with no PR and no ancestry
  containment are all KEEP per precedent. `release-1.0` /
  `release-unstable` / `release-0.1` ⇒ SKIP (release lines), even when
  compare says merged-into-default.
- **Driving the sweep from cron on automata** has more runtime quirks
  (jq paths, scratch dirs, flaky API, background jobs): see
  `sks-sweep` `references/sweep-scripting.md`. The generic two-pass apply
  recipe: `sks-sweep` `references/apply-pattern.md`. The full cron apply
  pattern and the current blocked backlog: `references/cron-sweep.md`.

## Verification

```bash
git worktree list && git branch -a
# open PRs still listed (no protected branch deleted, canonical
# working copy untouched) and deleted branches absent — the two reads
# live in references/github.md
```

## Memory loop

In memory-equipped environments, close the loop around the report:
`honcho_search "stale branch cleanup"` and `honcho_context` before
reporting reuse recurring context (branches a previous run flagged blocked
and why); `honcho_conclude` after it records one line per durable lesson.
Memory-less environments skip this section.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-task` — the fan-out that creates the worktrees/branches this skill
  reclaims.
- `sks-dev` — isolation worktree pattern (`../<repo>.fix`).
- `sks-land` — lands PRs (this skill only reclaims after landing, never
  merges).
- `sks-triage` `references/notification-sweep.md` — the companion
  org-wide GitHub hygiene sweep.
- `longhorn-volume-recovery` — the volume-side failure modes a
  DiskPressure-blocked disk produces (salvage-orphan pins,
  `LocalReplicaSchedulingFailure`).
- `sks-audit` — disk-pressure remediation for fleet nodes
  and the runtime host; this skill never sweeps disks.
