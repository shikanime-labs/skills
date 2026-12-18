---
name: sks-gc
description:
  "Use when reclaiming resources leaked by agent workflows: dangling jj
  bookmarks, skill-created workspaces, leftover working-copy dirs, stale merged
  branches, and branch-cleanup cron on automata."
version: 0.5.2
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - jj
      - gc
      - cleanup
      - workspaces
      - bookmarks
      - github
      - branches
    related_skills:
      - sks-async
      - sks-dev
      - sks-land
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Workspace Garbage Collection

Reclaim resources leaked by agent workflows: `jj` bookmarks with no open PR
and not on `main`, `jj` workspaces the skills created (`<repo>.<unit>`,
`<repo>.fix`), the sibling working-copy directories they leave on disk, and
stale fully-merged branches on GitHub remotes. Destructive — always dry-run
first.

## Available script

- `scripts/discover.py [REPO_DIR]` — print every GC candidate: dangling
  bookmarks (not trunk, no open PR) and skill workspaces with a clean/dirty
  guard per workspace. Dry-run only; never forgets or removes. Run it first,
  review the list, then apply manually (steps 2–4). It needs `jj`; on
  hosts without it, the GitHub sweep (step 5) is the whole job.

## When to Use

- After a finished or stalled `sks-async` fan-out or `sks-dev`
  isolation pass: workspaces and bookmarks pile up.
- "Clean up my dangling branches / orphan jj workspaces."
- "Delete the merged branches on GitHub" — the org-wide remote-branch sweep.
- The daily GitHub cleanup cron for `shikanime-labs` / `shikanime-studio` /
  `cloud-pi-native` — the full cron procedure and the current blocked
  backlog live in `references/cron-sweep.md`.
- Periodic hygiene on a repo worked across many parallel streams.
- A Longhorn disk reports DiskPressure, or the runtime host needs a disk
  sweep — not this skill: see
  `sks-audit references/host-health.md` for the
  disk-cleanup remediation (it never touches jj or workspace state).

## Hard rules

- **Dry-run first.** Print every candidate; never `forget`/`rm` on the same pass
  that discovers it. Require an explicit apply step after review.
- **Never drop `main` / `trunk` / `master`** or a bookmark with an OPEN PR.
- **Never forget a workspace with uncommitted changes.** Skip it and report —
  losing WIP is data loss. The same guard covers local dirty checkouts and
  git worktrees: surface them report-only, never clean them.
- **Never delete a remote branch with an open PR, a recent push (< 7 days),
  or protected status.** Blocked candidates are listed and re-checked next
  run, never forced.
- Operate in the repo root — when operating in an org repo, read
  `references/shikanime.md` for the canonical checkout location. The
  canonical workspace (named after the repo, no unit suffix) is NEVER a
  candidate.

## Procedure

Track the sweep in the execution ledger: one entry per reclaim class
(workspaces, dangling bookmarks, remote branches, scratch), marked complete only
when verification shows the class reclaimed, and marked skipped when the host
makes a class a no-op — the ledger is the execution record; status prose only
reports outcomes. Read `sks-context` for the ledger toolset of the harness in
use. `sks-task` routes the task notion.

On hosts without a `jj` binary (automata), steps 1–4 are no-ops: local
checkouts there are plain git with no sibling `<repo>.<unit>` dirs, and
parallel streams use `git worktree add` instead of jj workspaces. Local
cleanup on such hosts is `git worktree remove` for merged worktrees,
dry-run one day before removal.

1. **Discover** — run the dry-run scanner, review its output:

   ```bash
   cd "$(jj workspace root)"   # or the repo root; see
                               # references/shikanime.md for the
                               # canonical checkout location
   <skill-dir>/scripts/discover.py   # scripts/ resolves against the
                                          # skill dir, not the target repo
   ```

   The script lists `== dangling bookmarks ==` (names only; trunk and
   open-PR bookmarks already excluded) and `== skill workspaces ==`
   (`CLEAN <name> <path>` vs `DIRTY <name> <path>`).

2. **Apply** (only after review) — forget dangling bookmarks and clean
   workspaces:

   ```bash
   jj bookmark forget <dangling...>
   jj workspace forget <name...>       # already confirmed clean
   rm -rf <path>                        # ONLY the sibling dir from step 1
   ```

3. **Prune remote-tracking bookmarks no longer on origin** (safe, built-in):

   ```bash
   jj git fetch --remote origin
   ```

   Note: jj >= 0.43 removed `--prune`; deleted remote branches auto-prune on
   plain fetch (older builds keep `--prune`).

4. **Verify.**

   ```bash
   jj workspace list && jj bookmark list
   gh pr list --state open
   ```

5. **GitHub remote-branch sweep** (when the target is merged remote branches,
   not local jj state):

   ```bash
   gh api repos/<repo>/branches --paginate
   ```

   A branch is stale when its head is an ancestor of the default branch
   (`gh api repos/<repo>/compare/<default>...<branch>` with
   `status=="identical"` or `behind`) or its PR is closed/merged. Never touch
   the default branch, protected branches, `release/*` tags, or ghstack role
   branches (`<prefix>/base|head|orig`) — gate ghstack branches on the stack
   PR: OPEN means blocked, MERGED means the head/base pair is deletable,
   CLOSED-unmerged follows the 30-day rule. Delete stale branches older
   than 7 days:

   ```bash
   gh api -X DELETE repos/<repo>/git/refs/heads/<branch>
   # or, after a depth-1 clone:
   git push origin --delete <branch>
   ```

   Branches of closed-but-unmerged PRs are deleted only after 30 days idle.

   Squash-merged branches report `diverged` in compare (squash rewrites the
   commit). Cross-check in this order before classifying:

   1. `gh pr list --state all --head <b> --limit 1000` — state MERGED means
      stale.
   2. compare `identical|behind` means merged.
   3. reverse compare `<branch>...<default>` with `behind_by==0` means fully
      contained.

   Only then treat CLOSED (>30d) / no-PR per the rules above.

## What "resources from other skills" covers

- `sks-async` → one `jj workspace add ../<repo>.<unit>` per stream and a
  bookmark + PR branch per link on `origin`.
- `sks-dev` → `jj workspace add ../<repo>.fix` isolation dirs and
  `/tmp/wip*` scratch copies (the latter are manual — list, but never
  auto-`rm` without asking).
- Parallel-stream chains → branch bookmarks on `origin`; cleared by forgetting
  the bookmark plus `jj git fetch` (step 3).
- Plain-git repos (no `jj`) → `git worktree add` dirs instead of jj
  workspaces; same clean/dirty guard, reclaimed with `git worktree remove`
  after a one-day dry-run.

## Pitfalls

- `jj workspace forget` does NOT delete the on-disk directory — `rm -rf` it
  yourself after confirming it is the sibling skill dir, never the repo root.
- A dirty workspace skipped by the guard means real WIP; surface it, do not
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
- Remote-tracking bookmarks (`origin/...`) are cleared by plain
  `jj git fetch` on jj >= 0.43 (step 3), not `bookmark forget`.
- The canonical workspace (bare repo name, no dot/`-fix`) is never a candidate;
  don't fold the trunk working copy into GC (paths per
  `references/shikanime.md`).
- **jj 0.43 output formats.** Parsing plain output: (1) `bookmark list`
  lines are `name: CHANGEID commitid` — change-id FIRST, so
  `^name: ([0-9a-f])` never matches; (2) a deleted-tracking bookmark prints
  a bare `name (deleted)` line with NO colon and an indented `@origin: …`
  child — parse every non-indented line as a bookmark name, strip the
  `(deleted)` suffix; (3) `workspace list` has no `commit_id`/`target`
  keyword — use `-T 'name ++ "\t" ++ root ++ "\n"'`; (4) `op log`/`op show`
  templates have NO `time.start` or `parents` — id and description only.
- **Op-log forget pairs**: forget ops are preceded by `snapshot working
  copy` ops from OTHER workspaces; take `ids[-1]` (the op header immediately
  above the description line), never `ids[0]` — `ids[0]` is an unrelated
  snapshot and mislabels every forget. `forget workspace` descriptions may
  list several quoted names.
- **Forget-op evaluation is not evidence of emptiness**: `op show` prints
  the abandoned WC commit under BOTH 'Changed commits' and 'Changed working
  copy'; regex only the `-` lines' commit-id column, then re-check survival
  with `::id & ~::(trunk() | bookmarks())` — empty means gone, non-empty
  means keep.
- **Stale-WC truth without mutating**: `jj status` at the stale op
  (`--ignore-working-copy --at-op <op from the error text>`) + git porcelain
  in the worktree + files newer than `working_copy/*` mtimes (check-ignore
  filtered) — any of the three dirty ⇒ KEEP.
- **`jj workspace forget` runtime guard**: after forget, re-run the
  survival revset at the new head op; non-empty ⇒ `op restore <parent op>`
  immediately — the dry-run verdict can go stale before the apply.
- **jj 0.43 default output.** `jj workspace list` lines have no path
  column, and `jj bookmark list` prints `name: changeid desc` plus indented
  `@origin` continuation lines — parsing those with `awk '{print $1}'` yields
  trailing colons and `@origin` noise. `discover.py` templates the exact fields
  (`-T 'name ++ "\t" ++ root'` for workspaces, `-T 'name ++ "\n"'` for
  bookmarks); don't revert to awk on the default output.
- **Remote-branch staleness is per-repo.** The default branch name varies
  (`main`, `master`, `trunk`); read it per repo
  (`gh repo view --json defaultBranchRef`) instead of assuming — comparing
  against a hardcoded name marks everything stale on the wrong base. In
  REST responses the field is `.default_branch` (snake_case);
  `.defaultBranch` is the GraphQL name and renders empty in `gh api` jq
  filters — an empty default makes every branch compare against "".
- **Pre-parse `gh api` JSON defensively**: a proxied/rate-limited response
  can be a bare JSON string, so `json.loads` succeeds and
  `[p["state"] for p in pl]` dies with `string indices must be integers`.
  Guard with `isinstance(v, list)` after loads, not just JSONDecodeError.
- **The branches LIST endpoint does NOT expose
  `commit.commit.committer.date`** — `.[] | .commit.commit.committer.date`
  renders empty for every row, so a `pushed<7d` guard built on it silently
  never fires (2026-11-07 classify had 0 pushed<7d hits; the 2026-11-08
  apply re-check found 34/84 pending lines were actually <7d). Read the
  head date per-branch via the SINGLE-branch endpoint
  `repos/<org>/<repo>/branches/<name>` (the field exists there). Same trap
  as `.defaultBranch`: a field present on one endpoint may be absent on the
  sibling — never assume list and single responses match.
- **`gh api repos/<r> --jq "{}"` renders `{}` — an EMPTY object, not the
  repo JSON** — a `default_branch` read through it is always None and every
  repo SCANERRs identically (2026-11-20 classify pass 1: 22/22 "no
  default_branch"). Drop `--jq` and parse the raw response in Python.
- The GitHub compare API caps at 250 commits per side; a very long-lived
  branch reports `ahead` even when fully merged — cross-check with the PR
  state (`gh pr list --head <branch> --state merged`) before deleting.
  `gh pr list --head <branch>` defaults to `--limit 30`: a repo with >30
  closed PRs silently returns `[]` for older heads, making merged branches
  look like no-PR KEEP. Always pass `--limit 1000`.
- **Resolve a head's full PR history, not only its own PR.**
  `pulls?head=<org>:<branch>&state=all` gives the head's PRs, and
  `search/issues?q=org:<org>+is:pr+base:<branch>` gives the PRs stacked on
  it **as base**. Deleting a base branch auto-closes every open PR targeting
  it — a closed head PR does not make the branch dead.
- REST `DELETE /repos/{o}/{r}/branches/{b}` and `git/refs/heads/{b}` return
  404 for a `maintain`-level actor on a non-admined repo — the 404 is a
  permission mask, not absence. The repo reports `push: true` and the raw
  protocol accepts the same delete: clone the repo (the commit must be in
  the local object store), then `git push <url> --delete <branch>`. Read
  every row back with `branches/{b}` expecting `Branch not found`; a `204`
  from the REST path proves nothing when the path itself 404s.
- Restore a wrongly deleted head from its recorded sha with
  `git push <url> <sha>:refs/heads/<name>` while the commit is still
  reachable, then read the PR back: `mergeStateStatus` and the compare's
  `ahead_by` prove the diff survived.
- **`cloud-pi-native` is pull-only** for the agent identity — the
  remote-branch sweep is stranded there: report, never retry per-repo;
  archived repos are out of scope. Access and scope facts:
  `references/shikanime.md`.
- **Auto-delete-on-merge is NOT universal.** It varies per repo: one run
  found 18/18 merged heads already gone, the next found 66/78 still present
  (`machines`, `manifests`, `hakurei`, `websites` all retain merged-PR
  branches). Expect a mix; `ALREADY-GONE` is success, not failure — still
  re-validate each line's PR state before trusting it.
- **Renovate re-opens PRs on the same branch head.** A pending
  `pr-merged#N` line on a `renovate/*` branch often re-validates as
  BLOCKED open-pr#M — renovate pushed new commits and opened a fresh PR on
  the same branch after the old one merged (2026-11-07: 12/78 survivors
  were exactly this). Keep the survivor line; it resolves when the new PR
  merges.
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
jj workspace list && jj bookmark list
gh pr list --state open   # no protected bookmark forgotten,
                          # canonical working copy untouched
gh api repos/<repo>/branches --paginate --jq '.[].name'
                          # deleted branches absent
```

## Memory loop

In memory-equipped environments, close the loop around the report:
`honcho_search "stale branch cleanup"` and `honcho_context` before
reporting reuse recurring context (branches a previous run flagged blocked
and why); `honcho_conclude` after it records one line per durable lesson.
Memory-less environments skip this section.

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. The mapping file `sks-context` routes to for the harness in
  use carries the concrete primitives (execution ledger, board,
  delegation, scheduler, operator surface).
- `sks-async` — the fan-out that creates the workspaces/bookmarks this skill
  reclaims.
- `sks-dev` — isolation workspace pattern (`../<repo>.fix`).
- `sks-land` — lands PRs (this skill only reclaims after landing, never
  merges).
- `sks-triage` `references/notification-sweep.md` — the companion
  org-wide GitHub hygiene sweep.
- `longhorn-volume-recovery` — the volume-side failure modes a
  DiskPressure-blocked disk produces (salvage-orphan pins,
  `LocalReplicaSchedulingFailure`).
- `sks-audit` — disk-pressure remediation for fleet nodes
  and the runtime host; this skill never sweeps disks.
