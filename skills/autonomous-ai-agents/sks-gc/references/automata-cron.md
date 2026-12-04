# Automata cron sweep: apply pattern, script bugs, backlog

The daily GitHub cleanup cron for `shikanime-labs` / `shikanime-studio` /
`cloud-pi-native`. The skill forbids deleting on the discovery pass and a
cron has no reviewer — this file holds the working split and the state the
cron carries between runs.

## Cron apply pattern (dry-run day 1, apply day 2)

- Run N: classify all non-default branches on pushable non-archived repos,
  write DELETE candidates to `~/.hermes/gc-state/pending_delete.tsv`
  (`org/repo<TAB>branch<TAB>reason`), report as dry-run.
- Run N+1: re-validate each pending line (PR still merged/closed>30d, still
  >7d since push, not protected), delete via
  `gh api -X DELETE repos/<org>/<repo>/git/refs/heads/<branch>`, verify
  with a branches listing, then rewrite the pending file with survivors.
- ALWAYS run `merge_pending` right after apply in the same pass.

`merge_pending` must subtract every `DELETED`/`ALREADY-GONE` line from the
day's apply log before merging the new classify output into
`pending_delete.tsv`. When classify and apply run in the SAME cron pass,
the fresh classify output re-includes the branches apply just deleted;
without the subtraction tomorrow's apply wastes a pass on ALREADY-GONE
lines (2026-11-18: 46 new − 19 deleted = 27 real new candidates; merged
file 33 lines).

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

## Known blocked backlog (re-check each run)

- 2026-12-04: classify 85 rows (5 DELETE / 77 BLOCKED / 3 KEEP, 0
  SCANERR); pending was EMPTY at start → 0 applied, 5 DELETE queued for
  12-05 (machines fix/sd-card-hot-state#1792; manifests
  repin-automata-bw#3487, blocky-nodelevel#3483,
  blocky-ds-config-patch#3484, blocky-pod-network#3485). BLOCKED mix: 25
  open-pr, 13 closed-unmerged<30d, 39 pushed<7d.
- ghstack websites `gh/shikanime/30..45`: fully deleted as of the
  2026-11-16 scan — no `gh/*` branches remain on websites; backlog
  closed.
- Local git worktrees (plain-git repos use `git worktree add`, not jj):
  tracked in `pending_local_dirs.tsv`, dry-run one day before
  `git worktree remove`. 2026-12-04 removed 2 queued CLEAN merged
  worktrees (machines.hermesbump#1844, manifests.repin2#3617). Queue
  now: manifests.prune-egress (CLEAN, PR#3486 CLOSED-unmerged 12-03 —
  30d rule, re-check 2027-01-03). `machines.shim` (CLOSED#1836
  unmerged, created 12-01) left — 30d rule.
- Local sibling queue: `machines.rm-wakabox` still dirty report-only.
  `console.main` fork checkout (yorha-operator/console, branch
  fix/robot-convergence-regressions-main, last commit 11-27, no PR) —
  recent work, not stale.
- Local dirty canonicals: knix dirty = 2 untracked `.hermes-probe-a.nix`
  probe files (report-only).
