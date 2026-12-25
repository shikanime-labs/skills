# Git Recovery Recipes (Shikanime Checkouts)

## Contents

- [Committed directly to protected `main`](#committed-directly-to-protected-main)
- [Stray edit landed on a foreign WIP commit](#stray-edit-landed-on-a-foreign-wip-commit)
- [Proving a deletion landed upstream](#proving-a-deletion-landed-upstream)
- [Rebase an open PR onto moved main (single recipe, verified on #2048 → #2049)](#rebase-an-open-pr-onto-moved-main-single-recipe-verified-on-2048--2049)
- [Re-applying a stale PR diff silently reverts newer main](#re-applying-a-stale-pr-diff-silently-reverts-newer-main)
- [Folding working-copy edits into a pushed head](#folding-working-copy-edits-into-a-pushed-head)
- [A fix on a pushed head must be a child commit](#a-fix-on-a-pushed-head-must-be-a-child-commit)
- [Headless squash of a conflicted commit](#headless-squash-of-a-conflicted-commit)
- [Stale working-copy clobber under a moving base](#stale-working-copy-clobber-under-a-moving-base)
- [Mine a reverted diff before discarding it](#mine-a-reverted-diff-before-discarding-it)
- [Worktree dir vanishes mid-task (disk-full purge) — commits survive](#worktree-dir-vanishes-mid-task-disk-full-purge--commits-survive)
- [Verifying a push landed](#verifying-a-push-landed)
- [Rebuilding a branch onto moved main](#rebuilding-a-branch-onto-moved-main)
- [Compare shas at one fixed width](#compare-shas-at-one-fixed-width)
- [Cross-branch parity check](#cross-branch-parity-check)
Verified patterns for the git checkouts under
`~/Source/Repos/<host>/<orga>/<repo>`. A foreign WIP commit may already sit
on HEAD, and a background fetch can move the base under you.

## Committed directly to protected `main`

`manifests` `main` is ruleset-protected (see Branch discipline) — direct push is
rejected. If a commit lands on local `main` before branching, move it to a
branch and reset `main` to `origin/main`:

```bash
git fetch origin
git branch <branch>                    # snapshot the stray commit
git checkout main
git reset --hard origin/main           # trunk matches origin; <branch> keeps the stray
git push -u origin <branch>
# open PR --head <org>:<branch>; land via gh pr merge --squash --admin
```

Never `git push origin main` — protected. Land through the PR.

## Stray edit landed on a foreign WIP commit

If HEAD already sits on someone else's (or a prior session's) WIP commit, an
edit you make gets entangled with their work. Extract ONLY your edit without
orphaning theirs:

```bash
# revert your edit back to the WIP parent
git restore --source=HEAD --staged --worktree -- <file>
# fresh isolated branch off a pinned main (PIN the hash)
git fetch origin
git checkout -b <your-branch> <fixed-main-hash>
# re-apply your edit in the clean tree, then commit and push as normal
```

Pin the branch to a fixed `origin/main` hash so a background `git fetch`
can't move the base under you (see "Stale working-copy clobber" below). The
WIP parent (e.g. `88e3e876`) stays intact on its branch.

## Proving a deletion landed upstream

A removal merged upstream can still appear in a stale local listing. Verify
against the merged commit tree instead:

```bash
git fetch origin
git ls-tree -r --name-only <merge-commit> | grep -i <path> || echo "absent in tree"
git diff --stat <merge-commit>^ <merge-commit>
```

Trust the merged-tree view over a stale local listing when proving a
deletion landed.

## Rebase an open PR onto moved main (single recipe, verified on #2048 → #2049)

```bash
git fetch origin
git rebase origin/main                 # reseat the branch on the new main
# resolve conflicts (git status lists unmerged paths; edit files directly)
# files whose main version should win outright:
git checkout origin/main -- <file>
git rebase --continue
git push --force-with-lease origin <branch>  # the rebase rewrote published commits
# headRefOid must equal `git rev-parse HEAD`
gh pr view <n> --json state,headRefOid,mergeable
```

Collision triage before resolving: `git diff origin/main..HEAD --stat` shows
your branch's scope. If main landed content you were ALSO adding, DROP your
duplicate (`git checkout origin/main -- <file>` on that file) rather than
keeping both. Stale-version collision: when main's version of your file is
OLDER than yours (main STRIPPED it back), KEEP YOURS — verify by reading both
versions; if main's is an ancestor of yours, yours is correct.

## Re-applying a stale PR diff silently reverts newer main

Finishing someone's (or your own) stale PR branch by `git diff origin/main
origin/<branch> > patch && git apply --3way` re-applies the branch's view of
EVERY touched file — including hunks that revert newer main commits in the
same files. The apply exits 0, CI may even pass, and the revert ships as a
quiet rider on an unrelated change (machines#1626:
finishing a PR opened before the gateway-hostname cutover and the
hermes-agent pin reverted both — ssh host, a2a URL, flake.lock — inside a
"user isolation" change).

Rule: before applying a stale diff, diff it against current main per file and
classify each hunk:

```bash
git diff origin/main origin/<branch> > /tmp/stale.patch
git apply --3way /tmp/stale.patch     # apply
git diff origin/main -- <file>        # per file: is every hunk still wanted?
# for files where main moved past the branch, restore main's side for THOSE
# hunks only, keeping the branch's genuinely-new work (identities wiring):
git checkout origin/main -- <file>    # nuclear: only when EVERY hunk is stale
```

Files whose main version should win outright (reverted hostname/URL/pin
lines) get `git checkout origin/main -- <file>` or a targeted re-edit; files
carrying the branch's real feature stay. Grep the applied tree for tokens
main had already replaced (`git grep '<old-token>'`) — a stale revert always
resurrects an old token, and zero hits is the proof the rider is gone.

The finished diff must be reviewed against main, not against the branch tip
it came from: `git diff origin/main` of the RESULT, hunk by hunk.

When the stale branch is large or the classification is ambiguous, delegate
the finish instead of doing it inline: `sks-delegate` isolates the finish in
a fresh git worktree, so the per-hunk classification, the token grep, and the
result-vs-main review happen against a clean checkout without touching the
shared working copy. Same gates afterward (result diffed against main hunk by
hunk, CI on the pushed head).

## Folding working-copy edits into a pushed head

Git never folds working-copy edits into a commit for you. When the head is
already pushed and the edits belong to it, amend folds them in — the branch
then needs a lease push, because a rewritten head is not a fast-forward:

```bash
git status --porcelain --untracked-files=all  # the new edits are uncommitted
git add <files>
git commit -S --amend --no-edit               # fold + re-sign
git push --force-with-lease origin <branch>
```

## A fix on a pushed head must be a child commit

When the branch head is the pushed commit and already carries green checks
or a review, an edit must land as a CHILD commit, never an amend: the
amended head rewrites published history and stales the checks.

```bash
# edit the files, then:
git add <edited-file>
git commit -m "<delta subject>"
git push origin <branch>               # fast-forward, no force
```

An amend of a pushed head is only correct when nothing binds the old head —
no green checks, no review, no other session pushing — and the push then
needs `--force-with-lease`.

## Headless squash of a conflicted commit

`git rebase -i` of a commit carrying an unresolved conflict opens the
configured editor even in a non-TTY tool session — it dies mid-run, the fold
does NOT complete, and the resolution stays stranded in the working tree.
Every interactive git op that can spawn an editor takes a headless form — use
it whenever stdout is not a terminal:

```bash
GIT_SEQUENCE_EDITOR=true GIT_EDITOR=true \
  git rebase -i --autosquash origin/main  # fold without opening an editor
git status                                 # confirm where the rebase stopped
```

After ANY rebase that dies mid-run (panic, kill, timeout), read `git status`
before re-issuing — the partial run may have already stopped at a conflict,
and a blind re-run starts from a different state than the one you diagnosed.

## Stale working-copy clobber under a moving base

A background `git fetch` advancing the base does not touch the working tree,
but a `git rebase` or `git reset` issued between editing and committing
re-materializes files and discards OS-level edits made between calls.

Escape that WORKED: PIN to a fixed hash, edit AFTER the pin, and commit in
the SAME shell call as the edit:

```bash
# PIN — a fixed-hash base has no branch to follow
git checkout -b <branch> <current-origin-main-tip-hash>
# ... write the files, then in ONE call:
git add <files> && git commit -m "..."
```

- Do NOT interleave `git fetch` / `git rebase` between writing a file and
  committing — one reconcile wipes uncommitted edits.
- After ANY rebase or reset, re-read the key edited files before committing —
  a clean `git status` can mean REVERTED, not clean. Treat a rebase as a
  barrier: finish all edits first, or run it only on a clean tree.

## Mine a reverted diff before discarding it

A landed revert does not mean the reverted work was worthless. Triage each
reverted hunk: generic (kernel modules, services, image packaging) vs
host-specific (SOPS, tailscale, openssh, per-machine TPM/LUKS), then
backport the generic parts into the shared module (`modules/...`) — but
HARD-CODE the fixed config rather than exposing `mkOption` extension
points. Verified on `containerdisk.nix`: the user stripped every speculative
option (`kernelModules`, `extraPackages`, `usb.enable`, `machineInfo.enable`,
`cloudInit.enable`) in favor of inlined constants; the module kept only
`name` + `settings` passthrough. Opinionated template beats configurable
library. Before re-implementing a reverted service, check what NixOS already
provides natively (`disk-image.nix` ships `boot.growPartition`; timesyncd is
on by default). Verify the backport: `nix build .#packages.<system>.<name>
--dry-run` must eval the full graph with zero errors; parse + `treefmt` the
module before pushing.

## Worktree dir vanishes mid-task (disk-full purge) — commits survive

The host disk can hit 100% mid-session and macOS (or cleanup sweeps) purge
whole worktree directories (`~/Source/Repos/manifests-<unit>` gone; hit
TWICE in one session). Do not panic — the git object store is shared: the
commits live in the main checkout's `.git`, so nothing committed is lost.
Recovery (verified):

```bash
cd <main-checkout>                          # the surviving repo
git log --oneline <branch> -5               # confirm the commits survived
git worktree prune                          # drop the stale worktree entry
git worktree add <same-or-new-path> <branch>   # re-materialize the tree
```

Then continue work in the recreated dir. Pitfalls:

- Any `/tmp` scratch (decrypted plaintext, `.sops.yaml`, encrypt scripts) is
  GONE — keep decrypted artifacts under `/tmp` only transiently and expect to
  re-derive them from the committed encrypted file (decrypt again).
- Divergence: if a branch was force-updated from a lost copy, local and
  remote can diverge. Re-verify the surviving commit's content
  (`git show <commit>:<file> | decrypt ...`) before pushing, then resolve
  with `git push --force-with-lease`.
- Prevention: watch `df -h /` when jobs write big caches; prune
  `~/.cache/{pnpm,uv}` (`pnpm store prune`, `uv cache prune`) — freed 3G+
  in-session. Never clean `/private/tmp/<sibling-*>` dirs (other agents' WIP).
- The credential-helper gotcha after nix GC: if git pushes fail with
  "could not read Username", the pinned `gh` store path was garbage-collected;
  pass `-c credential.helper="$(command -v gh) auth git-credential"`.

## Verifying a push landed

A push success line proves nothing on its own. Verify the remote ref actually
moved:

```bash
git ls-remote origin refs/heads/<branch>   # bare remote SHA
gh api repos/<org>/<repo>/branches/<branch> --jq .commit.sha
```

A real move prints `<old>..<new> <branch> -> <branch>`; "Everything
up-to-date" means the remote already matches — do not retry the push. The
remote SHA must equal `git rev-parse HEAD`.

## Rebuilding a branch onto moved main

A branch whose base moved needs a rebuild that preserves ONLY the intended
files (verified pattern):

```bash
git fetch origin                        # get latest origin/main
git checkout -B <branch> origin/main   # fresh branch at trunk
git checkout <old-branch> -- <file1> <file2> ...  # ONLY intended files
git diff --stat origin/main..HEAD       # MANDATORY: diff vs base, not vs old branch
git push --force-with-lease origin <branch>
```

`git checkout <old-branch> -- <path>` copies whatever the OLD commit holds
for each listed path — unrelated edits to the same file ride along. Always
compare the new branch's diff against `main` (file list AND hunk size) before
pushing. If scope creep slipped through a merged PR, split it out with a
revert PR — then mine the reverted diff for reusable parts before discarding
it ("Mine a reverted diff before discarding it" below).

## Compare shas at one fixed width

A parentage guard that cuts a remote sha to 9 chars and compares it
against a 12-char local one fires on every branch. Truncate both sides to
the same width (`${PARENT:0:9}` both sides), then assert.

## Cross-branch parity check

The same fix ported to two branches is done when the net diff against each
base is byte-identical:

```bash
git diff <baseA>..<headA> -- <file> > /tmp/parity-a.diff
git diff <baseB>..<headB> -- <file> > /tmp/parity-b.diff
diff /tmp/parity-a.diff /tmp/parity-b.diff   # must be empty
rm /tmp/parity-a.diff /tmp/parity-b.diff
```

A failed parity check is not a passed one. Re-measure the net diff after
every child commit: a fix pushed on top of a wrong earlier commit shows the
*sum*, not the intended change, in the PR's file view.