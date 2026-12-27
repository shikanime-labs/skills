---
name: sks-split
description: >-
  Use when one commit or in-flight stack has grown multiple responsibilities
  and must be split into parallel sibling units or a parent/child stack,
  per unit pair by dependency.
version: 0.4.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-commit
      - sks-delegate
      - sks-land
      - sks-pr
      - sks-task
  hermes:
    tags:
      - git
      - split
      - stacked-prs
      - single-responsibility
    related_skills:
      - sks-delegate
      - sks-task
      - sks-commit
      - sks-pr
      - sks-converge
      - sks-harness
      - sks-land
platforms:
  - linux
  - macos
  - windows
---

# Split

Decide and execute the split of one oversized commit or in-flight stack into
units with a single responsibility each, as parallel siblings or a
parent/child stack. This skill owns the decision and the split mechanics;
`sks-delegate` owns unit isolation and `sks-task` owns fan-out after the
shape is settled.

## When to Use

- One commit (or dirty working copy) mixes two or more responsibilities.
- An in-flight chain turns out partially independent: some links build on
  earlier ones, some do not.
- Review feedback demands a change land as separate PRs.
- A PR turned out to carry mixed responsibilities (the range check found
  stray commits) and must be split into sibling PRs.

Not for: choosing units before any work exists (`sks-task`), moving a whole
existing stack onto a moved base (`sks-converge`), or isolating one unit you
already know is single (`sks-delegate`).

## Procedure

1. Enumerate responsibilities. Read the dirty change or chain
   (`git log origin/main..<branch> --oneline` and `git diff --stat`) and
   list each responsibility as a unit: its files, and what it is for. A unit
   that exists only to serve another unit is not a unit. Tests bundled with
   the code they test belong to the same unit, never a separate sibling.
   Size a unit by the reader: its point fits in one sentence without "and",
   and it can be reverted alone. These always separate:
   - a move, rename or reformat, whose rendered output is identical, from the
     change of behavior it prepares;
   - the shared base from the first consumer that needs it;
   - a fix found on the way from the work that found it;
   - a step that restarts or deletes something from the steps that do not.

2. Dependency-test every pair. For each unit pair A/B ask: does B's diff
   compile or make sense without A's files? Map the answer to a shape:

   | Relation                                         | Shape              |
   | ------------------------------------------------ | ------------------ |
   | B edits files or contracts A introduces          | parent/child stack |
   | A and B touch disjoint files, no shared contract | parallel siblings  |
   | One responsibility only, or inseparable hunks    | no split           |

   Inseparable means interleaved hunks in the same file that belong to both
   concerns; splitting those needs interactive rebase (`git rebase -i` with
   `edit`), which requires a TTY — surface that as a manual step instead of
   failing silently. Two
   units living in one new attrset (e.g. two services in one
   `systemd.services` block) are SEPARABLE hunks — do not call them
   inseparable just because they share a parent node.
   The sibling shape is the coherence tool: file-disjoint siblings
   keep the translation matrix at zero; a stacked child that
   translates between two paradigms is a defect, not a shape —
   prefer finishing one transition across a stack before opening
   the next. A migration is one stack: review it link by link, land it together.
   Each link leaves the repo working, since a merge queue may land them in
   parts; links that cannot are one PR.

3. Split each mixed commit, non-interactively. Two forms, by file shape:

   For a NEW file, take the full file from the mixed branch and script the
   removal of every other unit's block per sibling — assert each dropped
   block exists before removing it, and that the kept unit's marker is
   absent in the other sibling's variant afterwards.

   When units interleave across hunks of an EXISTING file, do hunk surgery
   instead: classify the hunks of `git diff <base> -- <changed files>` by
   a per-unit keyword, write one patch file per unit, branch each unit off
   `<base>`, and `git apply <unit>.patch` — `git apply` tolerates line
   offsets, so positions computed against the full diff still apply to a
   sibling missing the other hunks.

   A parent/child stack commits unit A first and the remainder (B) as the
   child on the same branch; parallel siblings get separate branches, each
   parented on the split point, and land as independent PRs.

4. Break a wrongly stacked chain. When an already-committed chain holds
   independent links, make them siblings: list the chain, then re-seat each
   independent link on its own branch from trunk:

   ```bash
   git log --oneline origin/main..<branch>
   git checkout -b <unit-branch> origin/main
   git cherry-pick <unit-sha>
   ```

   Pass explicit shas from the log. Dependent links stay stacked on the
   link they build on; siblings each parent directly on `origin/main`.

5. Isolate, branch per unit, push, land. One branch per unit; each
   unit gets its own PR per `sks-pr`. Isolate each sibling with
   `git worktree add ../<repo>.<unit> -b <branch> origin/main` — parallel
   siblings each parent directly on `origin/main`;
   no stack, so landing order is free. Commit per unit with the repo's
   required inline signing/author `-c` flags, push all sibling branches in
   one push, open one draft PR per unit, then close the mixed PR. Siblings
   land in any order through `sks-land`, all queued at once where the base
   has a merge queue; a stack lands there through its top PR.
   Commit descriptions follow `sks-commit`.

## Pitfalls

- Interactive git ops (`git rebase -i`, a message-less `git commit`) open
  an editor and fail in a non-TTY session — always pass `-m` or use the
  non-interactive patch forms.
- `git ls-files` shows the cumulative tree, not the commit's own
  contribution — verify splits with `git show --stat <rev>`.
- Search patterns like `git log --grep 'x'` silently match nothing when the
  subject differs; resolve commit shas from `git log` first.
- Split BEFORE pushing — a rewritten pushed head needs `--force-with-lease`;
  the rebuild recipe lives in `sks-commit`'s `references/git-recovery.md`.
- Splitting one dirty change twice: the second split operates on the
  remainder, not the original — re-run `git diff --stat` before each split.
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
  then edit the PR title/body. The other unit gets a fresh branch and PR.
  When both units touch the same option line, the second PR must rebase
  onto main after the first merges.
- **A trivial correctness fix and a design-level change riding the same
  commit are separate units, and the design unit ships as a DRAFT** — the
  operator may want to investigate the design part personally (open
  questions, blast-radius notes, and alternatives belong in its PR body)
  before it goes ready; never mark a draft ready without their word.

## Verification

```bash
git log origin/main..<branch> --oneline   # exactly one commit per unit
git diff <base>..<unit> --stat            # one responsibility, no overlap
```

Done when: every commit in the range holds exactly one responsibility, the
dependency shape matches the table, and each unit has its own branch.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first.
- `sks-delegate` — isolate one already-single unit.
- `sks-task` — fan-out once units and contracts are settled.
- `sks-converge` — move an existing stack onto a moved base, then resolve.
- `sks-land` — landing order for stacked PRs.

## Execution ledger

Track one entry per work item in the execution ledger (`sks-task`).
