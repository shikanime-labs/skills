---
name: sks-converge
description: >-
  Use when a jj stack needs restacking onto moved main, conflicts or divergent
  changes block the repo, or a PR's review threads, DoD ledger, and red required
  checks need reconciliation before landing.
version: 0.9.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - jj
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
platforms:
  - linux
  - macos
  - windows
---

# jj Convergence

Bring a jj repo of the target org back to pushable after its tree moves:
**restack** the stack onto the moved trunk, then resolve the two states that
block it — **conflicted revisions** and **divergent changes**. Reusable
standalone — any skill may call this loop directly, with or without the
restack. Exit condition: `conflicts()` and `divergent()` empty, bookmarks
unconflicted, every open review thread on the PR resolved, and every
required check green on the current head.

For org specifics, read `references/shikanime.md` when operating in
shikanime repos.

## When to Use

- Trunk moved (squash-landed PR, cascading rebase) and your stack must
  follow: "restack and resolve the conflicts".
- "Rebase my jj stack onto main and fix the conflicts."
- Any `jj log -r 'conflicts()'` output after moving revisions.
- `jj log` shows a change ID twice (`ab12cdef/0`, `ab12cdef/1`, tagged
  `(divergent)`), or a bookmark renders `feat??` / `(conflicted)` after a
  fetch.
- `jj git push` fails `Won't push commit ... since it has conflicts` or
  `Error: Bookmark <name> is conflicted` — come here before improvising.
- Another checkout rewrote a commit you also rewrote (stacked agents, two
  machines).
- The branch backs an open PR: "converge the PR" runs the jj plane above
  plus Procedures C and D — every open review thread resolved and every
  required check green before the handoff to `sks-land`.
- A required check on the PR went red after a push — converge it
  (Procedure D), never re-roll blindly.

## Prerequisites

- jj repo; the stack's bookmarks exist (`jj bookmark list`).
- `jj git fetch --remote origin` FIRST — the trunk must be current or you
  restack onto a stale `main@origin`, and divergence only becomes visible
  after the fetch imports the remote rewrite.

## Procedure 0 — restack onto moved main

Skip the rebase when the revisions already sit on the current trunk; Procedures
A and B work on any tree state. The layout sweep in step 4 applies whenever a
trunk move relocated a directory, resolved conflicts or not.

0. Census before touching anything.

   ```bash
   git fetch -q origin main
   for c in $(git rev-list --reverse <stack-head>..origin/main); do
     git merge-tree --write-tree --name-only <stack-head> "$c" >/dev/null 2>&1 \
       || echo "CONFLICT: $(git log -1 --format='%h %s' "$c")"
   done
   ```

   This names every trunk commit the stack conflicts with, and the files,
   before a rebase materializes a dozen conflicted revisions. One file with
   the same conflict on every commit is ONE decision: list the trunk's delta
   to that file (`git diff $(git merge-base <stack-head> origin/main)
   origin/main -- <file>`) and port it once into the file's new home (step 4
   / Procedure A.2.4).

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
     elsewhere. Rebasing a large stack another session authored, and the
     non-FF push that follows, is a confirm-first write: rebase locally
     only on an explicit word, and leave the remote untouched without one.

1. Baseline.

   ```bash
   cd <local checkout>
   jj bookmark list && jj log -r 'trunk()..mutable()' --limit 15
   ```

   Completion: bookmark set known; every stack rev visible.

2. Restack. Alias when defined, else scoped per bookmark:

   ```bash
   jj config get aliases | grep -q restack \
     && jj restack \
     || jj rebase -b <branch> --onto main@origin
   ```

   The alias expands to `jj rebase --onto trunk() --source
   "roots(trunk()..) & mutable()" --simplify-parents` — every mutable root
   onto trunk. Rebase auto-moves bookmarks; confirm with `jj bookmark list`
   after. Completion: no "skipped" lines for your revs.

3. Converge. Continue with Procedure A, then B, then C and D when the
   bookmark backs an open PR. Resolve bottom-up so each fix's parent
   stays stable — the oldest conflicted revision first. Procedure A ends
   with `@` restored, so every later edit below lands in the stack
   revision it targets, never in a new working-copy child.

4. Sweep the old layout when the trunk move relocated a directory your PR
   also touches. Unconditional on conflicts: trunk commits that ADD files
   inside it merge cleanly at the old (flat) path, so `conflicts()` can be
   empty and `jj resolve --list` never shows them. Edit the stack revision that
   owns the directory (`jj edit <change-id>`), relocate the stragglers into the
   layer and rewrite their internal relative imports (out-of-layer `../x`
   becomes `../../x`; `eslint --fix` handles import order). Any move made after
   `@` was restored snapshots into `@`, which no bookmark pushes — squash it
   into the owning rev (`jj squash --from @ --into <change-id>`) or redo it
   under `jj edit`. Restore `@` again before pushing.

## Procedure A — conflicted revisions

1. Locate.

   ```bash
   jj log -r 'conflicts()' --no-graph \
     -T 'change_id.short() ++ " | " ++ description.first_line() ++ "\n"'
   ```

   Empty output = no conflicts; go to Procedure B. `jj resolve --list` only
   works on the working-copy commit — on other revs it errors
   `No conflicts found at this revision`; use the revset.

2. Resolve oldest-first, re-scanning between revisions (resolving a
   parent re-materializes its children's conflicts — never trust the earlier
   list).

   1. `jj edit <change-id>` — checks the rev out.

   2. Read the conflict. jj's own marker dialect, NOT git's:

      ```text
      <<<<<<< conflict 1 of 1
      %%%%%%% diff from: <base> (parents of rebased revision)
      \\\\\\\\\\\\\\        to: <dest> (rebase destination)
      -old line
      +dest line
      +++++++ <rev> (rebased revision)
      your line
      >>>>>>> conflict 1 of 1 ends
      ```

      Side map: `%%%%%%% diff from:` block = the **destination** side (moved
      trunk); `+++++++ <rev>` block = the **rebased revision** (your change).
      Outside the markers = shared context.

   3. Hand-merge (keep context, combine both intents, delete every marker
      line) or whole-side pick:

      ```bash
      jj resolve --tool :ours <file>    # destination side (moved trunk)
      jj resolve --tool :theirs <file>  # your rebased change
      ```

   4. Port the trunk's post-fork deltas when a whole-file restructure makes
      a whole-side pick drop them: files split, moved, or deleted on the
      stack side resolve cleanly at hunk level but silently discard the
      trunk's newer semantics that lived in the dropped region — rotated
      keys, re-pinned IPs, new plugin wiring, changed defaults. Enumerate
      per conflicted file with `jj diff --from <fork-point> --to main@origin
      -- <file>`, port each semantic delta into the PR structure by hand,
      then grep the resolved tree for the stale values to confirm none
      survived.

   5. Saving the file auto-snapshots into the checked-out rev; the
      `(conflict)` tag disappears. `jj squash` only if you resolved in a
      child rev.

   6. Re-scan `conflicts()` → next rev.

3. Restore `@`. `jj edit` moved the working copy —
   `jj edit <original @ change-id>` before anything else snapshots into a
   stack rev.

## Procedure B — divergent changes

1. Locate.

   ```bash
   jj log -r 'divergent()' --no-graph \
     -T 'change_id.short() ++ " | " ++ description.first_line() ++ "\n"'
   ```

   A divergent change = one change ID on 2+ commits (`id/0`, `id/1`), shown
   tagged `(divergent)` in `jj log`. Bookmark display turns `name??` and
   `jj bookmark list` shows `(conflicted)` with `@origin (ahead by N, behind
   by N)`.

2. Pick the surviving twin. Default = YOUR local rewrite (the remote twin
   is usually a stale push or another agent's duplicate). Diff them first:

   ```bash
   jj diff --from <id>/0 --to <id>/1
   ```

3. Converge — abandon the losing twin, then repoint the bookmark. Both
   steps are required; abandoning alone leaves the bookmark conflicted and
   push rejected:

   ```bash
   jj abandon <id>/0                        # losing twin
   jj bookmark set <branch> -r <id>/1       # winner — offset form REQUIRED
   jj git push --remote origin -b <branch>  # reads [move sideways ...]
   ```

   Bare `<id>` (no `/N`) errors `Change ID ... is divergent` on a divergent
   change — always address twins by offset.

4. Verify.

   ```bash
   jj log -r 'divergent()' --no-graph    # empty
   jj bookmark list                       # no (conflicted), no name??
   ```

## Procedure C — open review threads on the PR

Runs when the converged bookmark backs an open PR: Procedures 0, A, and B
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
   open pertinent threads get fixed in the PR workspace, pushed, then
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
     in the merged tree: fix at the root cause in the PR workspace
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
jj log -r 'conflicts()' --no-graph    # empty
jj log -r 'divergent()' --no-graph    # empty
jj bookmark list # bookmarks on the rewritten revs
jj git push --remote origin -b <branch>
```

A restacked bookmark already on origin is rewritten non-FF: the push output
reads `[move sideways from <old> to <new>]` — expected shape, not an error.
Where the org's host setup requires it, push with the org's push-signing
overrides — read `references/shikanime.md` when operating in shikanime
repos for the exact flags; the host re-signs server-side on squash-merge.
After a successful push, run `sks-gc`: restacking rewrites commits, so the
old revs turn up empty (`jj log -r 'empty()'`) and any isolation workspace
whose unit is finished is now stale. Dry-run first, then forget the finished
artifacts. When the pushed bookmark backs an open PR, convergence is not
done until Procedure C has reconciled its review threads and Procedure D
has read every required check green on the current head — report only
after both planes pass the read-back.

## Pitfalls

- **Push rejects conflicts.** `Won't push commit ... since it has conflicts`
  and `Bookmark <name> is conflicted` are the gate doing its job — converge
  more; resolve, never bypass, never force-push a stack branch.
- **Pushable is not reconciled.** A green push with open review threads is
  half a convergence: when the bookmark backs a PR, Procedure C still owes
  every open thread an evidence comment and a resolve before the run
  reports.
- **Green once is not green.** A fix and re-push moves the head and voids
  every earlier check verdict; a verdict read on a stale head is not
  evidence.
- **Stale trunk.** Restacking without `jj git fetch` rebases onto old
  `main@origin` — wasted resolution work.
- **Clean `conflicts()` ≠ correct tree.** Descendant patches replayed
  against hand-resolved parents can silently revert a file to an older
  shape — the merge succeeds against the wrong base and jj flags no
  conflict, so the branch pushes and fails only at eval time. Audit the
  final tree against the pre-restack head before pushing (see
  Verification). For Nix machines repos the concrete gate is the per-host
  eval sweep (`nix eval .#nixosConfigurations.<h>.config.system.build.toplevel.drvPath`
  — see `nixos-config-verification`); `nix-instantiate --parse` proves
  syntax only, never scope or option merges.
- **Shared working copy.** The alias's `roots(trunk()..) & mutable()` restacks
  every mutable root, including other sessions' WIP; with concurrent editors,
  prefer the scoped `jj rebase -b <branch> --onto main@origin`.
- **Immutable PR-internal history.** A long-lived PR stack can carry commits
  older than `trunk()` that jj marks immutable (pushed via an earlier remote
  bookmark position or covered by `tags()`/`untracked_remote_bookmarks()`);
  `jj rebase -s <root> -d main` then fails `N immutable commits`. Rebasing
  only the bookmark-visible top commits silently orphans the rest — the PR
  push then lands a truncated stack missing schema/module commits. Diagnose
  with `jj log -r '::@ & mutable()'` vs the original depth, then rebase the
  true root with `jj rebase --ignore-immutable` (this repo's own PR branch —
  never shared history).
- **Resurrection by reference.** After abandoning a twin, ANY command that
  references it (`jj new <a> <b>` merge of both twins, `jj show <id>/0`)
  makes it reachable again and re-diverges the change. Abandon, then never
  name it again.
- **Offset is mandatory.** `jj bookmark set <name> -r <id>` on a divergent
  change fails; use `<id>/1`. This also bites `jj describe -r <id>`.
- **Hidden ≠ gone.** `jj abandon` hides the twin; `jj bookmark list` may keep
  showing it `(hidden)` under the conflicted entry until the bookmark is
  repointed and pushed.
- **`jj resolve --list` on non-head revs errors** — the `conflicts()` revset
  is the locator.
- **Marker dialect.** Parsing git-style `<<<<<<<` only mangles the file; the
  real sides live under `%%%%%%%` / `+++++++`.
- **Twin churn is the failure mode of hand-resolving on the wrong rev.**
  Resolving in a non-child `@` (or a merge of the twins) makes `jj squash`
  fork parallel resolved copies — change ids end up divergent with CONFLICT
  twins, and every `jj abandon` of the working copy re-seeds a new merge
  child. Guard rails: (1) always `jj edit` INTO the conflicted change before
  editing files; (2) `jj squash --from @ --into <rev>` only when `<rev>` is
  `@-` (the parent) or `@` itself — the exception is folding a deliberate
  working-copy fixup into the owning ancestor commit, which jj replays
  cleanly onto the descendants; (3) after any abandon, never reference the
  abandoned id again — find survivors via description search
  (`jj log -r 'description("...")'`), not by old ids. `jj new <hidden-twin>
  -d <other>` creates a MERGE, not a revival — use `jj rebase -s` instead.
- **tsc parity needs built workspace deps.** Diffing `tsc --noEmit` error sets
  against the old head is meaningless until workspace packages
  (`@cpn-console/shared`, `hooks`, …) are built: unbuilt deps resolve as
  TS2307 and silently suppress downstream errors, faking a cleaner baseline.
  Build them in BOTH trees before comparing; accept an error as pre-existing
  only after a counterfactual run on pristine trunk shows it.

## Verification

```bash
jj log -r 'conflicts()' --no-graph   # empty
jj log -r 'divergent()' --no-graph   # empty
jj status                            # @ restored, no stray M files
jj bookmark list # bookmarks on the rewritten revs, unconflicted
jj git push --remote origin -b <branch>      # accepted, no conflict rejection
# PR plane, when the branch backs an open PR: enumeration query in
# references/resolve.md — every thread must read back resolved;
# every required check green on the current head (references/pr-resolve.md
# Gate 3)
```

After a multi-commit restack, audit the final tree, not just the conflict
state:

```bash
jj diff --from <pre-restack-head> --to <new-head> --stat
```

Account for EVERY entry as trunk content or a deliberate port — anything
else is a silent regression. The pre-restack head stays reachable after
the rebase: `jj log -r '::<orig-head>'` maps change-ids to the original
commits, and `jj file show -r <orig-sha> -- <path>` recovers the intended
content of any file.

## See also

- `sks-watch` — bounded watch for landing waits; the script polls, the
  runner discharges.
- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-land` — rewritten stack PRs land there; never force-push stack
  branches.
- `references/pr-resolve.md` — the GitHub plane (review threads, DoD
  ledger, red required checks, approvals): Procedure C runs its Gate 4
  thread loop, Procedure D its Gate 3 checks loop, Gate 1 routes here, and
  Gate 3 drives this loop back onto the PR.
- `sks-dev` — landing gates; never force-push stack branches.
- `sks-split` — carve the stack into units before resolving when one commit
  mixes them.
- `sks-delegate` — isolate before resolving when the main checkout is
  crowded; mandatory fresh-workspace isolation for every implementation
  unit.
- `sks-task` — multi-link stacks whose streams each need this loop.
- `sks-gc` — reclaim empty revs and stale workspaces afterwards.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
