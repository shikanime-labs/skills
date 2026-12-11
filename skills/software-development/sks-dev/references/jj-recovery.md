# jj Recovery Recipes (Shikanime Checkouts)

## Contents

- [Committed directly to protected `main`](#committed-directly-to-protected-main)
- [Stray edit landed on a foreign WIP commit](#stray-edit-landed-on-a-foreign-wip-commit)
- [`jj describe -F` does not exist](#jj-describe--f-does-not-exist)
- [`jj checkout` does not exist](#jj-checkout-does-not-exist)
- [`git ls-files` reflects the stale checked-out tree](#git-ls-files-reflects-the-stale-checked-out-tree)
- [Rebase an open PR onto moved main (single recipe, verified on #2048 → #2049)](#rebase-an-open-pr-onto-moved-main-single-recipe-verified-on-2048--2049)
- [Re-applying a stale PR diff silently reverts newer main](#re-applying-a-stale-pr-diff-silently-reverts-newer-main)
- [Squash into an already-pushed `@` is refused — the edits are already there](#squash-into-an-already-pushed--is-refused--the-edits-are-already-there)
- [Splitting a snapshot edit out of an already-pushed `@`](#splitting-a-snapshot-edit-out-of-an-already-pushed-)
- [Headless squash of a conflicted commit — jj panics opening its editor](#headless-squash-of-a-conflicted-commit--jj-panics-opening-its-editor)
- [Stale working-copy clobber under a moving bookmark](#stale-working-copy-clobber-under-a-moving-bookmark)
- [Mine a reverted diff before discarding it](#mine-a-reverted-diff-before-discarding-it)
- [Workspace dir vanishes mid-task (disk-full purge) — commit survives](#workspace-dir-vanishes-mid-task-disk-full-purge--commit-survives)
- [Verifying push landing inside an isolation workspace (no `.git`)](#verifying-push-landing-inside-an-isolation-workspace-no-git)
- [jj version quirks (this build)](#jj-version-quirks-this-build)
- [Rebuilding a branch whose bookmark is immutable](#rebuilding-a-branch-whose-bookmark-is-immutable)
- [Quote jj `-T` templates](#quote-jj--t-templates)
- [Compare shas at one fixed width](#compare-shas-at-one-fixed-width)
- [Cross-branch parity check](#cross-branch-parity-check)
Verified patterns for the jj-managed checkouts under
`~/Source/Repos/<host>/<orga>/<repo>`. The checked-out git working copy is
jj-controlled: git `main`/`HEAD` refs can lag `origin/main`, and a foreign WIP
commit may already sit under `@`.

## Committed directly to protected `main`

`manifests` `main` is ruleset-protected (see Branch discipline) — direct push is
rejected. If a commit lands on local `main` before branching, move it to a
branch and reset `main` to `origin/main`:

```bash
jj bookmark create <branch> -r @         # snapshot the stray commit
jj bookmark set main -r main@origin --allow-backwards
jj new main                              # WC on trunk; <branch> keeps the stray
jj bookmark track <branch> --remote=origin
jj git push --remote origin --bookmark <branch>
# open PR --head <org>:<branch>; land via gh pr merge --squash --admin
```

Never `git push origin main` — protected. Land through the PR.

## Stray edit landed on a foreign WIP commit

If `@` already sits on someone else's (or a prior session's) WIP commit, an edit
you make gets entangled with their work. Extract ONLY your edit without
orphaning theirs:

```bash
# revert your edit back to the WIP parent
jj restore --to @ --from @- <file>
# fresh isolated change off main@origin (PIN the hash)
jj new -m "<your subject>" <fixed-main-hash>
# re-apply your edit in the clean WC, then commit/branch/push as normal
```

Pin the parent to a fixed `main@origin` hash so a background `jj git fetch`
can't clobber the working copy (see "Stale working-copy clobber" in SKILL.md).
The WIP parent (e.g. `88e3e876`) stays intact on its bookmark.

## `jj describe -F` does not exist

`jj describe -F <file>` errors with a bare "Usage:" in jj 0.44 — there is no
`-F` (file) flag. The file-based form is `jj describe --stdin < <file>` (reads
the message from stdin; multi-line bodies with trailers are safer via a file,
same reason gh `--body-file` beats inline `--body`).
Also: passing `-r @` before `--stdin` works, but bare `jj describe --stdin`
(default rev `@`) is sufficient in a single-change workspace.

## `jj checkout` does not exist

This jj version has no `jj checkout` subcommand (errors "unrecognized
subcommand 'checkout'"). To move the working copy onto a bookmark/branch:

```bash
jj edit <bookmark>       # sets WC revision; new empty change left behind if any
```

`jj add` is also absent — use `jj file track` for new files only; tracked files
need no staging (see the SKILL.md note).

## `git ls-files` reflects the stale checked-out tree

In a jj checkout the git index tracks the *checked-out* commit, which can lag
`origin/main` after a reset/fetch. A removal merged upstream can still appear in
`git ls-files`, giving a false "not removed" reading. Verify against the merged
commit tree instead:

```bash
jj git fetch --remote origin
jj new main@origin                      # resync the local checkout first
git ls-tree -r --name-only <merge-commit> | grep -i <path> || echo "absent in tree"
git diff --stat <merge-commit>^ <merge-commit>
```

Trust the merged-tree view, not `git ls-files`, when proving a deletion landed.

## Rebase an open PR onto moved main (single recipe, verified on #2048 → #2049)

```bash
jj git fetch --remote origin
jj rebase -d main@origin -r @          # -r @ works: @ is the change, not the bookmark
# resolve conflicts (jj status lists 2-sided conflict paths; edit files directly)
jj restore --from main@origin --to @ <files whose main version should win outright>
# rewrites + re-points bookmark; commit-msg hook re-runs
jj describe -m "<same description>"
jj git push --remote origin -b <branch>   # "move sideways" — no force needed
# headRefOid must equal `jj log -r @ -T commit_id`
gh pr view <n> --json state,headRefOid,mergeable
```

Collision triage before resolving: `jj diff -r <new-main> --stat` vs your own
diff. If main landed content you were ALSO adding, DROP your duplicate
(`jj restore --from main@origin` on that file) rather than keeping both.
Stale-version collision: when main's version of your file is OLDER than
yours (main STRIPPED it back), KEEP YOURS — verify by reading both versions;
if main's is an ancestor of yours, yours is correct.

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
a fresh jj workspace, so the per-hunk classification, the token grep, and the
result-vs-main review happen against a clean checkout without touching the
shared working copy. Same gates afterward (result diffed against main hunk by
hunk, CI on the pushed head).

## Squash into an already-pushed `@` is refused — the edits are already there

`jj squash -r @` fails with "would rewrite N immutable commits" once `@` is
a published bookmark — even when the working-copy changes are not yet
committed. The working-copy edits already live on `@`; no fold needed:

```bash
jj diff -r @ --stat          # confirms the new edits are already part of @
jj sign -r @                 # rebase/describe rewrites drop signatures
jj bookmark set <branch> -r @
jj git push --remote origin -b <branch>
```

## Splitting a snapshot edit out of an already-pushed `@`

When `@` IS the pushed head (bookmark on `@`), editing files makes jj's
snapshot absorb the edit into the PUBLISHED commit — the bookmark follows the
change id, so the next push is a sideways force-push that rewrites published
history. The section above accepts that rewrite when nothing binds the old
head; when the correction must be a CHILD commit (the pushed head already
carries green checks or a review), split the snapshot back out:

```bash
cp <edited-file> /tmp/keep.nix                  # save the edited version
jj restore --from <pushed-sha> <edited-file>    # @ back to pushed content
jj new                                          # empty child of @
cp /tmp/keep.nix <edited-file>                  # the child carries the delta
jj describe -m "<delta subject>" && jj sign -r @
jj bookmark set <branch> -r @
git push --force-with-lease=<branch>:<old-head-sha> <remote-url> <child-sha>:refs/heads/<branch>
```

The rewritten parent loses its signature — harmless when the squash takes only
the head commit's signature. Prevent the whole dance by running `jj new` BEFORE
editing in a workspace whose `@` is a pushed commit.

## Headless squash of a conflicted commit — jj panics opening its editor

`jj squash` of a commit carrying an unresolved conflict opens the configured
editor (helix) even in a non-TTY tool session — it dies mid-run with
`thread 'main' panicked ... crossterm ... reader source not set`, the fold does
NOT complete, and the working-copy resolution stays stranded in `@` while the
target commit keeps its conflict. Every mutating jj op that can spawn an
editor takes a headless form — use it whenever stdout is not a terminal:

```bash
jj squash --use-destination-message   # folds without opening an editor
jj describe -r @- --stdin < msg-file  # then restore the intended message
jj sign -r @- && jj bookmark set <branch> -r @- --allow-backwards
```

After ANY jj op that dies mid-run (panic, kill, timeout), read
`jj log -r 'main@origin..@'` before re-issuing — the partial run may have
already moved the resolution into `@`, and a blind re-run folds from a
different state than the one you diagnosed.

`--use-destination-message` inherits the destination's ENTIRE description as
the folded message — if the destination carried a GitHub PR body (markdown
`#` headings), the commit subject reads `# Problem`. Describe the destination
with the proper commit shape BEFORE folding, or re-describe `@-` after.

## Stale working-copy clobber under a moving bookmark

When the workspace parent is a moving bookmark (`main@origin`), a background
`jj git fetch` advancing it makes every MUTATING op (`jj commit`, `jj
snapshot`, `jj file track`) auto-update-stale the WC and re-materialize
tracked files from the new parent — discarding OS-level edits made between
calls. The read-only `jj workspace update-stale` does the same on itself.

Escape that WORKED: PIN to a fixed hash, edit AFTER the pin, and commit in
the SAME shell call as the edit:

```bash
# PIN — a fixed-hash parent has no bookmark to follow
jj new <current-main@origin-tip-hash>
# ... write the files, then in ONE call:
jj commit -m "..."
```

- Do NOT use `jj workspace add -r <hash>` as the fix — it pollutes the new
  WC (phantom "Added 904 files") and still reverts.
- Do NOT interleave `jj git fetch` / `jj new` / `update-stale` between
  writing a file and committing — one reconcile wipes uncommitted edits.
- `jj commit` leaves `@` as an EMPTY child; the real commit is `@-`'s
  parent. Verify with `jj diff --stat -r <commit-id>` (not `-r @`).
- After ANY `update-stale`, re-read the key edited files before
  describing/committing — `jj status` "no changes" can mean REVERTED, not
  clean. Treat `update-stale` as a barrier: finish all edits first, or run
  it only on a clean WC.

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

## Workspace dir vanishes mid-task (disk-full purge) — commit survives

The host disk can hit 100% mid-session and macOS (or cleanup sweeps) purge
whole workspace directories (`~/Source/Repos/manifests-<unit>` gone; hit
TWICE in one session). Do not panic — the jj repo store is shared:
the commit (by change-id) lives in the main checkout's `.jj`, so nothing
authored+described is lost. Recovery (verified):

```bash
cd <main-checkout>                          # the surviving jj repo
jj log -r '<change-id-prefix>'              # confirm the commit survived
jj workspace forget <name> 2>/dev/null      # drop the stale workspace entry
jj workspace add <same-or-new-path> -r <change-id>   # re-materialize the tree
```

Then continue work in the recreated dir. Pitfalls:

- Any `/tmp` scratch (decrypted plaintext, `.sops.yaml`, encrypt scripts) is
  GONE — keep decrypted artifacts under `/tmp` only transiently and expect to
  re-derive them from the committed encrypted file (decrypt again).
- Divergence: if you re-`jj squash`ed into the change from a lost copy earlier,
  the change-id may be divergent (`rusxlqky/0`, `/1`). Resolve with
  `jj bookmark set <b> -r <change>/<N> --allow-backwards` then
  `jj abandon <other-N>`; always re-verify the surviving commit's content
  (`jj file show -r <change> <file> | decrypt ...`) before pushing.
- After recreation, the git mirror may be stale: `jj git export` before any
  direct `git -C <main>/.git push` (see SKILL.md silent-push no-op section).
- Prevention: watch `df -h /` when jobs write big caches; prune
  `~/.cache/{pnpm,uv}` (`pnpm store prune`, `uv cache prune`) — freed 3G+
  in-session. Never clean `/private/tmp/<sibling-*>` dirs (other agents' WIP).
- The credential-helper gotcha after nix GC: if git pushes fail with
  "could not read Username", the pinned `gh` store path was garbage-collected;
  pass `-c credential.helper="$(command -v gh) auth git-credential"` and
  re-export jj state first (`jj git export`).

## Verifying push landing inside an isolation workspace (no `.git`)

`git ls-remote origin` fails in a `jj workspace add` sibling ("'origin' does
not appear to be a git repository" — the workspace carries no git remote
wiring), and `gh` fails there too ("not a git repository"). Two verified
alternatives:

```bash
jj git push --remote origin --bookmark <branch> --dry-run
# "Bookmark <branch>@origin already matches <branch>" + "Nothing changed." → landed
# must equal `jj log -r @ -T commit_id`
gh api repos/<org>/<repo>/branches/<branch> --jq .commit.sha
```

"move sideways from X to Y" in the real push output is the affirmative
signal; "Nothing changed" on the dry-run means the remote already matches —
do not retry the push.

## jj version quirks (this build)

- `jj workspace add` takes NO `--git` flag — git-backed by default in a
  colocated repo. Plain `jj workspace add -r main@origin <dir>` works. A
  workspace added from OUTSIDE the repo needs `jj -R <repo-path> workspace
  add <dest>`; run follow-up commands from INSIDE the new workspace dir.
- `jj git fetch` takes NO positional remote arg — `jj git fetch origin`
  errors `unexpected argument 'origin'`. Use plain `jj git fetch`.
- `jj bookmark forget <name>@origin` errors `Invalid string expression`. To
  drop a deleted remote bookmark, just run `jj git fetch` — it reports
  `bookmark: <name>@origin [deleted] untracked` and cleans it up.
- `jj add` does not exist — edited files already tracked in the parent are
  auto-included in the working-copy commit; only NEW untracked files need
  `jj file track <path>`. (Where a skill says `jj add`, ignore it.)
- `jj describe -F <file>` does not exist — use `jj describe --stdin <
  <file>` for multi-line bodies with trailers.
- `jj checkout` does not exist — `jj edit <bookmark>` instead.
- Resolve a commit by short change-id prefix directly:
  `jj log -r '<prefix>'`. Grep `jj log -T` if the exact rev does not resolve.
- `committer()` does not exist in the template language — use `author.*`
  fields, or `git log -1 --format='%cn <%ce>'` from the original checkout.

## Rebuilding a branch whose bookmark is immutable

A pushed bookmark is immutable — `jj rebase -d main -r <branch>` fails with
"Commit ... is immutable". Recovery (verified pattern):

```bash
jj git fetch                        # get latest main@origin
jj new -m "<same description>" -r main@origin   # fresh commit on trunk
jj restore --from <old-branch> --to @ <file1> <file2> ...  # ONLY intended files
jj diff -r @ --stat                # MANDATORY: diff vs base, not vs old branch
jj bookmark set <branch> -r @ --allow-backwards
jj git push --remote origin -b <branch>   # lease semantics: fails on fetch mismatch
```

`jj restore --from` copies whatever the OLD commit holds for each listed
path — unrelated edits to the same file ride along. Always compare the new
commit's diff against `main` (file list AND hunk size) before pushing. If
scope creep slipped through a merged PR, split it out with a revert PR —
then mine the reverted diff for reusable parts before discarding it
("Mine a reverted diff before discarding it" below).

## Quote jj `-T` templates

`jj log -r @ -T 'commit_id.short()'` — an unquoted `()` is a bash syntax
error, not a jj one, and the wrapper gets blamed for it. Same for any
`$(…)` whose inner command carries a quoted revset: write the command to a
script file instead of nesting quotes.

## Compare shas at one fixed width

A parentage guard that cuts a remote sha to 9 chars and compares it
against a 12-char local one fires on every branch. Truncate both sides to
the same width (`${PARENT:0:9}` both sides), then assert.

## Cross-branch parity check

The same fix ported to two branches is done when the net diff against each
base is byte-identical:

```bash
jj diff --from <baseA>@origin --to <headA> --git <file> > /tmp/parity-a.diff
jj diff --from <baseB>@origin --to <headB> --git <file> > /tmp/parity-b.diff
diff /tmp/parity-a.diff /tmp/parity-b.diff   # must be empty
rm /tmp/parity-a.diff /tmp/parity-b.diff
```

`-r` and `--from` are mutually exclusive — `jj diff -r <rev> --from <base>`
is a usage error, and a failed parity check is not a passed one.
Re-measure the net diff after every child commit: a fix pushed on top of a
wrong earlier commit shows the *sum*, not the intended change, in the
PR's file view.
