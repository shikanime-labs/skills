---
name: sks-split
description:
  "Use when one commit or in-flight stack (jj or plain git) has grown
  multiple responsibilities and must be split into parallel sibling units
  or a parent/child stack, per unit pair by dependency."
version: 0.2.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - jj
      - git
      - split
      - stacked-prs
      - single-responsibility
    related_skills:
      - sks-delegate
      - sks-async
      - sks-commit
      - sks-pr
      - sks-converge
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Split

Decide and execute the split of one oversized commit or in-flight stack into
units with a single responsibility each, as parallel siblings or a
parent/child stack. This skill owns the decision and the split mechanics,
in jj form and in git-only form (fleet checkouts carry no jj);
`sks-delegate` owns unit isolation and `sks-async` owns fan-out after the
shape is settled.

## When to Use

- One commit (or dirty working copy) mixes two or more responsibilities.
- An in-flight chain turns out partially independent: some links build on
  earlier ones, some do not.
- Review feedback demands a change land as separate PRs.
- A PR turned out to carry mixed responsibilities (the range check found
  stray commits) and must be split into sibling PRs.

Not for: choosing units before any work exists (`sks-async`), moving a whole
existing stack onto a moved base (`sks-converge`), or isolating one unit you
already know is single (`sks-delegate`).

## Procedure

1. Enumerate responsibilities. Read the dirty change or chain
   (`jj diff -r @ --stat`, `jj log -r 'main@origin..@'`; in a git-only
   checkout `git log origin/main..<branch> --oneline` and
   `git diff --stat`) and list each responsibility as a unit: its files,
   and what it is for. A unit that exists only to serve another unit is not
   a unit. Tests bundled with the code they test belong to the same unit,
   never a separate sibling.

2. Dependency-test every pair. For each unit pair A/B ask: does B's diff
   compile or make sense without A's files? Map the answer to a shape:

   | Relation                                         | Shape              |
   | ------------------------------------------------ | ------------------ |
   | B edits files or contracts A introduces          | parent/child stack |
   | A and B touch disjoint files, no shared contract | parallel siblings  |
   | One responsibility only, or inseparable hunks    | no split           |

   Inseparable means interleaved hunks in the same file that belong to both
   concerns; splitting those needs interactive `jj split`, which requires a
   TTY — surface that as a manual step instead of failing silently. Two
   units living in one new attrset (e.g. two services in one
   `systemd.services` block) are SEPARABLE hunks — do not call them
   inseparable just because they share a parent node.
   The sibling shape is the coherence tool: file-disjoint siblings
   keep the translation matrix at zero; a stacked child that
   translates between two paradigms is a defect, not a shape —
   prefer finishing one transition across a stack before opening
   the next.

3. Split each mixed commit, non-interactively. `jj split` without `-m`
   opens the diff editor and fails in a non-TTY session. Selected paths stay
   in the ORIGINAL change; the remainder lands in a NEW child commit:

   ```bash
   # parent/child stack: A first, remainder (B) as the child
   jj split -m "<unit A subject>" <A's files>
   jj describe -m "<unit B subject>"        # describes the new child @

   # parallel siblings: A and B both parented on the split point
   jj split --parallel -m "<unit A subject>" <A's files>
   jj describe -m "<unit B subject>"
   ```

   After a `--parallel` split both siblings are ancestors of `@`; give each
   its own bookmark and land as independent PRs.

   Git-only form: for a new file, take the full file from the mixed branch
   and script the removal of every other unit's block per sibling — assert
   each dropped block exists before removing it, and that the kept unit's
   marker is absent in the other sibling's variant afterwards. When units
   interleave across hunks of an EXISTING file, do hunk surgery instead:
   classify the hunks of `git diff <base> -- <changed files>` by a per-unit
   keyword, write one patch file per unit, branch each unit off `<base>`,
   and `git apply <unit>.patch` — `git apply` tolerates line offsets, so
   positions computed against the full diff still apply to a sibling
   missing the other hunks.

4. Break a wrongly stacked chain. When an already-committed chain holds
   independent links, make them siblings with explicit change ids:

   ```bash
   jj log -r 'main@origin..@' --no-graph \
     -T 'change_id.short() ++ " " ++ description.first_line() ++ "\n"'
   jj parallelize <change-id-A> <change-id-B>
   ```

   Pass change ids from the log, never a description-range revset:
   `description("x")::description("y")` can resolve empty and `parallelize`
   then reports "Nothing changed" with exit 0 — a silent no-op.

5. Isolate, bookmark per unit, push, land. One bookmark per unit; each
   unit gets its own PR per `sks-pr`. In a git-only checkout, isolate each
   sibling with `git worktree add ../<repo>.<unit> -b <branch>
   origin/main` — parallel siblings each parent directly on `origin/main`;
   no stack, so landing order is free. Commit per unit with the repo's
   required inline signing/author `-c` flags, push all sibling branches in
   one push, open one draft PR per unit, then close the mixed PR. Siblings
   land in any order; a native stack lands top-first with `gh stack merge`
   (`sks-land`). Commit descriptions follow `sks-commit`.

## Pitfalls

- `jj split <paths>` without `-m` opens the diff editor; in a non-TTY it
  fails with "Failed to edit description" and leaves a temp file behind.
  Always pass `-m`.
- `jj file list -r <rev>` shows the cumulative tree, not the commit's own
  contribution — verify splits with `jj diff -r <rev> --stat`.
- Template revsets like `description("x")` silently match nothing when the
  description differs; resolve change ids from `jj log` first.
- A pushed bookmark is immutable — split BEFORE pushing, or follow the
  rebase-into-fresh-commit recovery in `sks-dev`'s landing procedure.
- Splitting one dirty change twice: the second `jj split` operates on the
  remainder child, not the original — re-run `jj diff -r @ --stat` before
  each split.
- Create the successor PRs BEFORE closing the mixed PR — the closing
  comment must reference real PR numbers, never placeholders you invented.
- The range check is the split trigger itself: `git log
  origin/main..<branch> --oneline` must list only your commits before any
  PR or rebase; a stray foreign commit in a shared checkout means split or
  drop first, because a rebase replays the whole range onto main. To split
  a stray: `git cherry-pick <sha>` onto its own worktree branch — it is
  enumerated and dependency-tested like any other responsibility, and it
  becomes its own sibling PR rather than silently riding another.
- Eval each sibling independently (`nix eval
  .#packages.x86_64-linux.<image-pkg>.drvPath` per worktree) — a sibling
  that only evaluates in the combined tree is a hidden dependency; reshape
  per the dependency table before opening PRs.
- A per-unit patch carries only the hunks classified into it — same-unit
  changes in OTHER files are NOT included. After building each unit
  branch, `git diff <base> --stat` must show exactly that unit's files
  before push; a missing file means the classification silently dropped it.
- A split force-pushes every unit branch, which voids any approval bound
  to the old heads — request fresh approvals on the NEW heads before
  merging.
- **Repurposing the mixed PR as one unit** (operator: "split the PR") keeps
  its issue cross-links and CI history: `git reset --hard origin/main` on
  the mixed branch, apply only that unit's hunks, sign-commit, force-push,
  then `gh pr edit` the title/body. The other unit gets a fresh branch and
  PR. When both units touch the same option line, the second PR must rebase
  onto main after the first merges.
- **A trivial correctness fix and a design-level change riding the same
  commit are separate units, and the design unit ships as a DRAFT** — the
  operator may want to investigate the design part personally (open
  questions, blast-radius notes, and alternatives belong in its PR body)
  before it goes ready; never mark a draft ready without their word.

## Verification

```bash
# jj
jj log -r 'main@origin..@' --no-graph \
  -T 'change_id.short() ++ " [" ++ description.first_line() ++ "]\n"'
jj diff -r <each-unit> --stat   # one responsibility per commit, no overlap
# git-only
git log origin/main..<branch> --oneline   # exactly one commit per unit
git diff <base>..<unit> --stat            # one responsibility, no overlap
```

Done when: every commit in the range holds exactly one responsibility, the
dependency shape matches the table, and each unit has its own bookmark or
branch.

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. The mapping file `sks-context` routes to for the harness in
  use carries the concrete primitives (execution ledger, board,
  delegation, scheduler, operator surface).
- `sks-delegate` — isolate one already-single unit.
- `sks-async` — fan-out once units and contracts are settled.
- `sks-converge` — move an existing stack onto a moved base, then resolve.
- `sks-land` — landing order for stacked PRs.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-context` for the ledger toolset of the harness in use.
`sks-task` routes the task notion.
