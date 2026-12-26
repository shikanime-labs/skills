---
name: sks-converge
description: >-
  Use when a branch needs restacking onto moved origin/main, hits merge
  conflicts or has diverged, or a PR's review threads, DoD ledger, and red
  required checks need reconciling before landing.
version: 0.9.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-delegate
      - sks-gc
      - sks-investigate
      - sks-watch
  hermes:
    tags:
      - git
      - rebase
      - conflicts
      - divergence
      - recovery
    related_skills:
      - sks-dev
      - sks-delegate
      - sks-task
      - sks-land
      - sks-review
      - sks-gc
      - sks-harness
      - sks-investigate
      - sks-watch
platforms:
  - linux
  - macos
  - windows
---

# Convergence

Bring a git repo of the target org back to pushable after its tree moves:
**restack** the branch onto the moved trunk, then resolve the two states that
block it — **merge conflicts** and **a diverged branch**. Reusable
standalone — any skill may call this loop directly, with or without the
restack. Exit condition: no unmerged paths in `git status`, the branch in
sync with its remote, every open review thread on the PR resolved, and every
required check green on the current head.

For org specifics, read `references/shikanime.md` when operating in
shikanime repos.

## When to Use

- Trunk moved (squash-landed PR, cascading rebase) and your commits must
  follow: "restack and resolve the conflicts".
- "Rebase my branch onto origin/main and fix the conflicts."
- Any unmerged paths in `git status` after moving commits.
- `git status` reports the branch has diverged from `origin/<branch>` — ahead
  and behind after a fetch — or `git pull` reports "Not possible to
  fast-forward".
- `git push` is rejected `! [rejected] ... (non-fast-forward)` or
  `(fetch first)` — come here before improvising.
- Another checkout rewrote a commit you also rewrote (stacked agents, two
  machines).
- The branch backs an open PR: "converge the PR" runs the git plane above
  plus Procedures C and D — every open review thread resolved and every
  required check green before the handoff to `sks-land`.
- A required check on the PR went red after a push — converge it
  (Procedure D), never re-roll blindly.

## Prerequisites

- git repo; the branch exists (`git branch -vv`).
- `git fetch origin` FIRST — the trunk must be current or you restack onto a
  stale `origin/main`, and divergence only becomes visible after the fetch
  imports the remote rewrite.

## Procedure 0 — restack onto moved main

Skip the rebase when the commits already sit on the current trunk; Procedures
A and B work on any tree state. The layout sweep in step 4 applies whenever a
trunk move relocated a directory, resolved conflicts or not.

0. Census before touching anything.

   ```bash
   git fetch -q origin main
   for c in $(git rev-list --reverse <branch-head>..origin/main); do
     git merge-tree --write-tree --name-only <branch-head> "$c" \
       >/dev/null 2>&1 \
       || echo "CONFLICT: $(git log -1 --format='%h %s' "$c")"
   done
   ```

   This names every trunk commit the branch conflicts with, and the files,
   before a rebase materializes a dozen conflicted commits. One file with
   the same conflict on every commit is ONE decision: list the trunk's delta
   to that file (`git diff $(git merge-base <branch-head> origin/main)
   origin/main -- <file>`) and port it once into the file's new home (step 4
   / Procedure A).

   Two decisions the census feeds:

   - **Relevance is judged by the TREE at the branch head, never by its
     ancestry.** A branch that deletes the file or moves the mechanism to
     another layer makes a fix for it moot there, even when the branch
     carries the commit that introduced the bug:
     `git ls-tree -r --name-only <head>` and `git show <head>:<path>`
     decide, not the log. Reading the log and concluding "the bug is
     live on this branch too" is the error.
   - **A `restack on <PR N>` instruction: read N first**
     (state, head and changed files — the query lives in
     `references/resolve.md`). When N deletes the file
     being fixed or relocates the layer it lives in, the fix has no object
     on N — land it on trunk as its own unit and restack N onto that trunk,
     and tell the user the order was inverted and why before landing
     elsewhere. Rebasing a large series of commits another session authored,
     and the non-FF push that follows, is a confirm-first write: rebase
     locally only on an explicit word, and leave the remote untouched without
     one.

1. Baseline.

   ```bash
   cd <local checkout>
   git branch -vv && git log --oneline -n 15 origin/main..HEAD
   ```

   Completion: branch state known; every commit in the series visible.

2. Restack. Rebase the branch onto the moved trunk:

   ```bash
   git fetch origin
   git checkout <branch> && git rebase origin/main
   ```

   The rebase replays the branch's commits onto the trunk and moves the
   branch pointer automatically; confirm with `git log --oneline
   origin/main..HEAD` after. Completion: the rebase runs to completion with
   no unresolved conflict, and every intended commit sits on the new base.

3. Converge. Continue with Procedure A, then B, then C and D when the
   branch backs an open PR. Resolve in rebase order so each fix's parent
   stays stable — the oldest conflicted commit first. Procedure A ends with
   the working tree clean, so every later edit below lands in the commit it
   targets.

4. Sweep the old layout when the trunk move relocated a directory your PR
   also touches. Unconditional on conflicts: trunk commits that ADD files
   inside it merge cleanly at the old (flat) path, so `git status` can be
   clean and no conflict ever surfaces. Fix the commit that owns the
   directory — open an interactive rebase and mark it `edit`
   (`git rebase -i origin/main`), relocate the stragglers into the layer and
   rewrite their internal relative imports (out-of-layer `../x` becomes
   `../../x`; `eslint --fix` handles import order). Amend the edited commit
   and continue the rebase. Verify the tree before pushing.

## Procedure A — merge conflicts

1. Locate. The rebase stops at the first conflicted commit; `git status`
   lists the unmerged paths.

   ```bash
   git status --porcelain --untracked-files=all | grep '^UU\|^AA\|^DD'
   ```

   Empty output = no conflicts; go to Procedure B.

2. Resolve oldest-first, re-scanning between commits (resolving a parent
   re-materializes its children's conflicts — never trust the earlier list).

   1. The rebase is already paused at the conflicted commit; resolve it in
      place, then `git rebase --continue` to advance.

   2. Read the conflict. Git's standard marker dialect:

      ```text
      <<<<<<< HEAD
      trunk side (the destination you are rebasing onto)
      =======
      your side (the commit being replayed)
      >>>>>>> <commit> (your rebased commit)
      ```

      Side map: the `<<<<<<< HEAD` block = the **destination** side (moved
      trunk); the `>>>>>>> <commit>` block = **your rebased change**.
      Outside the markers = shared context.

   3. Hand-merge (keep context, combine both intents, delete every marker
      line) or whole-side pick:

      ```bash
      git checkout --ours <file>    # destination side (moved trunk)
      git checkout --theirs <file>  # your rebased change
      ```

   4. Port the trunk's post-fork deltas when a whole-file restructure makes
      a whole-side pick drop them: files split, moved, or deleted on the
      branch side resolve cleanly at hunk level but silently discard the
      trunk's newer semantics that lived in the dropped region — rotated
      keys, re-pinned IPs, new plugin wiring, changed defaults. Enumerate
      per conflicted file with `git diff <fork-point>..origin/main -- <file>`,
      port each semantic delta into the PR structure by hand, then grep the
      resolved tree for the stale values to confirm none survived.

   5. Stage the resolved file (`git add <file>`); the unmerged marker clears.

   6. `git rebase --continue` → next conflict, or completion.

3. Completion. The rebase finishes and you are back on the branch with a
   clean working tree.

## Procedure B — a diverged branch

1. Locate.

   ```bash
   git status                       # "have N and M different commits"
   git rev-list --left-right --count origin/<branch>...<branch>
   ```

   A diverged branch = local and remote tips both carry commits the other
   lacks; `git status` reports the branch is ahead and behind its upstream.

2. Pick the surviving side. Default = YOUR local rewrite (the remote twin is
   usually a stale push or another agent's duplicate). Diff them first:

   ```bash
   git log --left-right --oneline origin/<branch>...<branch>
   ```

3. Converge — reconcile the two tips into one. Both the local and the remote
   ref must end on the same commit; reconciling only one side leaves the
   branch diverged and the next push rejected:

   ```bash
   # keep your local rewrite — repoint the remote to it
   git push --force-with-lease origin <branch>
   # or keep the remote — reset the local branch to it
   git fetch origin && git reset --hard origin/<branch>
   ```

   Pick one. The `--force-with-lease` push fails if the remote moved again
   since your last fetch, so re-fetch and re-decide instead of clobbering.

4. Verify.

   ```bash
   git status                                             # branch in sync
   git rev-list --left-right --count origin/<branch>...<branch>   # 0	0
   ```

## Procedure C — open review threads on the PR

Runs when the converged branch backs an open PR: Procedures 0, A, and B
made the branch pushable, this procedure makes the PR reconciled. The
reconciliation buckets and gate detail live in `references/pr-resolve.md`
Gate 4, the thread enumeration and resolve commands live in
`references/resolve.md`, and the bot-comment evaluation in
`references/coderabbit.md`.

1. Enumerate every unresolved review thread on the PR. Issue-level and
   PR-level comments do not gate — only inline threads count. Completion:
   every unresolved thread listed with author, path, and first comment.

2. Verify each point against the current head before writing any fix — a
   review is a snapshot of a past head, and post-review commits often
   already deliver the point. Completion: every thread classified as
   covered by the head tree or still open.

3. Reconcile per the Gate 4 buckets. Covered threads resolve with an
   evidence comment citing the exact diff lines or command output; still
   open pertinent threads get fixed in the PR worktree, pushed, then
   resolved; not-pertinent threads post one rationale comment before
   resolving — never resolve silently. A fix with no stated root cause
   routes to `sks-investigate` instead of resolving as done.

4. Re-request the reviewer on the new head — remove then re-add the review
   request. Resolving threads does not clear `CHANGES_REQUESTED`; that
   state comes from submitted reviews, not thread state.

5. Read back: every thread resolved, approval re-verified on the current
   head (queries in `references/resolve.md`). Landing stays with
   `sks-land` — this procedure reconciles, it never merges.

## Procedure D — required checks on the PR

Runs after Procedure C: the push moved the head, so every earlier check
verdict is void. The checks query, its exit codes, the failing-job log read
and the rerun command live in `references/pr-resolve.md` Gate 3 — read it
when a required check is red.

1. Read the required checks on the current head: green = done, pending =
   hand the wait to `sks-watch`, never poll it inside this conversation.
   Completion: every verdict names the current head, never a stale one.

2. Red required check — this procedure classifies from the failing job's
   log, never from the check name; classification comes in three kinds:

   - **Flake** (network hiccup, runner boot, download timeout): never
     allows unbounded re-runs — one bounded rerun of the failed jobs. A
     second identical failure gets traced as a real fault, not re-rolled.

   - **Caused by this change** (the log names the diff), or by base drift
     in the merged tree: fix at the root cause in the PR worktree
     (`sks-delegate`), re-push, re-review the new head. A lint failure on
     commit metadata is fixed by rewrapping the commits, not the code. A
     fix with no stated root cause routes to `sks-investigate`.

   - **Pre-existing or infra** (fails on the base too): change nothing;
     report `BLOCKED: required check <name> — failing on main —
     <recovery>`.

3. Re-verify the checks on the current head after every fix and re-push;
   repeat until every required check is green there. Non-required red
   checks and bot findings under a passed gate are noise — report them,
   never fix them. This procedure does not recommend an admin merge past a
   red required check; landing stays with `sks-land`.

## Push gate (all procedures)

```bash
git status                                    # no unmerged paths, clean tree
git branch -vv                                # branch on the rewritten commits
git push --force-with-lease origin <branch>
```

A restacked branch already on origin is rewritten non-FF: push it with
`--force-with-lease` so a concurrent remote move is not clobbered. Where the
org's host setup requires it, push with the org's push-signing overrides —
read `references/shikanime.md` when operating in shikanime repos for the
exact flags; the host re-signs server-side on squash-merge. After a
successful push, run `sks-gc`: restacking rewrites commits, so the old
commits turn up unreachable (`git log` no longer lists them) and any isolation
worktree whose unit is finished is now stale. Dry-run first, then remove the
finished artifacts. When the pushed branch backs an open PR, convergence is
not done until Procedure C has reconciled its review threads and Procedure D
has read every required check green on the current head — report only after
both planes pass the read-back.

## Pitfalls

- **Push rejects a non-fast-forward.** `! [rejected] ... (non-fast-forward)`
  or `(fetch first)` means the remote moved — fetch and converge more;
  resolve, never bypass, and never bare `--force` a branch another session
  may be pushing to.
- **Pushable is not reconciled.** A green push with open review threads is
  half a convergence: when the branch backs a PR, Procedure C still owes
  every open thread an evidence comment and a resolve before the run
  reports.
- **Green once is not green.** A fix and re-push moves the head and voids
  every earlier check verdict; a verdict read on a stale head is not
  evidence.
- **Stale trunk.** Restacking without `git fetch origin` rebases onto old
  `origin/main` — wasted resolution work.
- **A clean conflict state is not a correct tree.** Commits replayed against
  hand-resolved parents can silently revert a file to an older shape — the
  rebase succeeds against the wrong base and git flags no conflict, so the
  branch pushes and fails only at eval time. Audit the final tree against
  the pre-restack head before pushing (see Verification). For Nix machines
  repos the concrete gate is the per-host eval sweep
  (`nix eval .#nixosConfigurations.<h>.config.system.build.toplevel.drvPath`
  — see `nixos-config-verification`); `nix-instantiate --parse` proves
  syntax only, never scope or option merges.
- **Shared working copy.** A rebase rewrites the current branch in place. On
  a shared checkout with concurrent editors, isolate first (`sks-delegate`)
  so the rewrite does not collide with their WIP.
- **Rebasing onto the wrong base drops commits.** A `git rebase --onto
  <new-base> <old-base>` with an incorrect `<old-base>` drops or duplicates
  commits — the PR push then lands a truncated series missing
  schema/module commits. Verify the full commit set
  (`git log --oneline origin/main..HEAD`) matches the intended series before
  pushing.
- **tsc parity needs built workspace deps.** Diffing `tsc --noEmit` error
  sets against the old head is meaningless until workspace packages
  (`@cpn-console/shared`, `hooks`, …) are built: unbuilt deps resolve as
  TS2307 and silently suppress downstream errors, faking a cleaner baseline.
  Build them in BOTH trees before comparing; accept an error as pre-existing
  only after a counterfactual run on pristine trunk shows it.

## Verification

```bash
git status                       # no unmerged paths, no stray changes
git branch -vv                   # branch on the rewritten commits, in sync
git push --force-with-lease origin <branch>      # accepted
# PR plane, when the branch backs an open PR: enumeration query in
# references/resolve.md — every thread must read back resolved;
# every required check green on the current head (references/pr-resolve.md
# Gate 3)
```

After a multi-commit restack, audit the final tree, not just the conflict
state:

```bash
git diff <pre-restack-head> <new-head> --stat
```

Account for EVERY entry as trunk content or a deliberate port — anything
else is a silent regression. The pre-restack head stays reachable after the
rebase: `git reflog` lists the original commits, and `git show <orig-sha>:<path>`
recovers the intended content of any file.

## See also

- `sks-watch` — bounded watch for landing waits; the script polls, the
  runner discharges.
- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-land` — rewritten branch PRs land there; never force-push shared
  branches.
- `references/pr-resolve.md` — the GitHub plane (review threads, DoD
  ledger, red required checks, approvals): Procedure C runs its Gate 4
  thread loop, Procedure D its Gate 3 checks loop, Gate 1 routes here, and
  Gate 3 drives this loop back onto the PR.
- `sks-dev` — landing gates; never force-push shared branches.
- `sks-split` — carve the series of commits into units before resolving when
  one commit mixes them.
- `sks-delegate` — isolate before resolving when the main checkout is
  crowded; mandatory fresh-worktree isolation for every implementation
  unit.
- `sks-task` — multi-link series whose streams each need this loop.
- `sks-gc` — reclaim orphaned commits and stale worktrees afterwards.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
