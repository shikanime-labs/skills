# Nix Lock Bumps

Read from `references/dependency-bumps.md` when the diff moves `flake.lock` or a
Nix pin. Step numbers are the ones of that file.

**2b — flake.lock bumps, nix ecosystem.** The lock is a set of git revs, not
versions. Shape-check every new rev BEFORE any API call: a git rev is exactly 40
hex chars — count with `${#rev}`. A wrong-length rev, e.g. 60 chars, can never
resolve, GitHub 404s the full string and every truncation of it, so the lock is
hand-edited, not generated: `blocking`, fix is `nix flake update <input>`. A
lock that also lost its trailing newline is confirmed hand-edited — nix always
writes flake.lock with one. Then verify each new rev exists upstream and record
its date, and see what the bump actually carries between the old and new revs:

```bash
gh api repos/<owner>/<repo>/commits/<newrev> \
  --jq '"\(.commit.committer.date) | \(.commit.message | split("\n")[0])"'
gh api repos/<owner>/<repo>/compare/<oldrev>...<newrev> \
  --jq '.commits[] | .sha[0:8] + " " + (.commit.message | split("\n")[0])'
```

Judge each intermediate commit against what the consuming flake actually
imports, grep `flake.nix` for the input's uses, e.g. `devlib.devenvModules.*`: a
bump whose commits only touch files the flake never imports, scaffold templates,
docs, ci of the upstream repo, is a no-op for this repo — report as `learning`,
not blocking. When the upstream's intermediate commits are themselves lockfile
maintenance, commit subjects say nothing, judge by changed paths instead: `gh
api "repos/<owner>/<repo>/compare/<oldrev>...<newrev>" --jq '.files[].filename'`
and grep that list against the flake's imported modules — only a changed path
the flake actually imports can bite. In the reverse direction — intermediate
commits DO touch files the flake imports — name the affected modules in the
review body as `learning` and cite the passing build checks as the compatibility
evidence; never silently approve it as if it were a no-op. Added lines must
carry `narHash`es. A rev bump that keeps the SAME narHash is a tree-identical
rebase upstream, the new rev's tree is byte-identical — no content change:
harmless, note it as `learning` so the reviewer doesn't hunt for a phantom
change — but ONLY when the new rev actually resolves; an invalid rev keeping the
old narHash is hand-edit evidence, not a rebase. A rev bump with no narHash at
all is a broken lock.

**Deliberate pins: a digest bump can roll back the pin's purpose.** When the
input being bumped was recently pinned on purpose — to carry a fork/local fix,
or to sit BEFORE an upstream breakage — the bot's "newer" rev may undo exactly
that. Before reviewing such a bump, read why the pin exists, the commit or PR
that set it, then verify the pin's purpose survives at the new rev:

```bash
# 1. is the fix present at the new rev? fetch the file the fix touched and grep
gh api "repos/<owner>/<repo>/contents/<fixed-file>?ref=<newrev>" \
  --jq .content | tr -d '\n\r ' | base64 -d | grep -c "<fix-marker>" 
# 2. is the new rev an ancestor of the current pin? total_commits=1 means the
#    new rev is the DIRECT PARENT of the fix commit — a pure rollback
gh api "repos/<owner>/<repo>/compare/<newrev>...<currentrev>" --jq .total_commits
```

Red flags: the lock's `lastModified` DECREASES between old and new entries, the
"new" rev is older; the fix marker greps to zero at the new rev. When the pin
exists because the newer rev's build depends on a tool version nixpkgs does not
ship yet, an `overrideAttrs`/fetchpatch overlay that fails to apply, fetch that
tool's package file at the LOCKED nixpkgs rev and check its `version` — the
overlay failing against the shipped version is `blocking`, and the safe-bump
condition is nixpkgs propagating the tool fix, not the input rev moving. When
the pin's purpose is verified broken at the new rev, the verdict is
REQUEST_CHANGES naming the safe-bump precondition — and closing is not enough:
Renovate recreates digest bumps for rev-pinned git URLs, so land a config PR
BEFORE closing the bot PRs. Scope the ignore to the broken revs, not the input:
a `packageRules` entry with `matchDepNames` + `ignoreVersions` listing only the
specific broken revs, so the input keeps receiving normal bumps, operator
directive — blanket `ignoreDeps` is refused: it freezes all future updates to a
healthy input. Name the upstream condition for dropping each ignore in the PR
body. Before closing, re-read the rev the PR NOW pins, `pulls/<N>/files` patches
— Renovate silently retitles and re-pushes, so the title's digest can be stale;
every distinct broken rev the bot has proposed needs its own `ignoreVersions`
entry or it returns the next day.

**The strongest flake.lock proof: re-resolve locally.** When CI builds nothing,
see the skipped-matrix test in
`references/dependency-bumps-checks.md`, prove the lock yourself: fetch head's
`flake.nix` + `flake.lock` via the contents API into a scratch dir, copy the
lock aside, and re-lock:

```bash
cp flake.lock flake.lock.pr
nix --extra-experimental-features nix-command flake lock --accept-flake-config
diff flake.lock.pr flake.lock && echo IDENTICAL
```

A byte-identical re-resolve means nix itself fetched every input and validated
every rev and narHash at fetch — strictly stronger than eyeballing the diff or
checking the lock's JSON shape. Do NOT verify per input with `nix flake metadata
<url>` and compare narHashes by hand: fetch flakes return empty, false
mismatches, and the follows-chain node suffixes, `flake-parts` vs
`flake-parts_2`, make the input-name→node mapping error-prone. The whole-flake re-
resolve sidesteps both. `--no-write-lock-file` is not a flag of `nix flake lock`
on nix 2.x — copy the lock aside and diff after. Running as a non-trusted user,
nix prints
`warning: ignoring the client-specified setting 'trusted-public-keys'`
when the flake's `nixConfig` requests restricted settings — benign noise;
the exit code and the lock diff are the verdict.

When a build check goes red on a nix lock bump, root-cause the failing
derivation before blaming the lock: grep `--log-failed` for `error: Cannot
build` — the drv path encodes the failing package and version, e.g.
`zizmor-1.32.0.drv`, and the build-script panic line below it names the root
cause. Fetch that package's `package.nix` at the old and new nixpkgs revs,
`raw.githubusercontent.com/NixOS/nixpkgs/<rev>/pkgs/by-name/<x>/<pkg>/package.nix`,
and diff the `version` — a package that only breaks
at the new rev means the pin landed inside an upstream breakage window; this is
`blocking`, merging turns main red, not pre-existing noise. When the failure is
a vendored patch or override failing to apply, locate where it lives before
blaming the lock: grep the repo tree at head — if the repo holds no copy, the
override lives in an upstream input and the fix must land there, drop it if the
new version already carries the fix, else rebase the patch; say so in the review
body instead of asking the lock PR to fix code it does not contain. A failing
drv hash that is IDENTICAL across two different pins of the same input is not
rev-caused at all: it means a shared bootstrap-chain derivation, stdenv tools
like patchelf, is being rebuilt from source and its vendored patch no longer
applies — hydra has the outputs prebuilt so every local eval and check stays
green while CI, which builds from source, fails fleet-wide on both arches. Prove
which side you are on with requisites:
`nix-store -q --requisites <bare-nixpkgs>#stdenv.drvPath | grep <failing-drv>`
— absent from bare nixpkgs but
present in the PR's image closure means an input/overlay layer forces the from-
source rebuild; present in neither eval closure yet failing in CI means cache-
masking, the drv only breaks when actually built: reproduce with `nix-store -r
<drv>`. The fix is not reverting the PR but re-pinning to a pre-breakage window:
bisect candidate revs by eval'ing the top-level drv and grepping its requisites
for the poison drv, preferring the oldest rev that still carries the bump's
motivating feature. Find the upstream fix commit, `gh api
"repos/NixOS/nixpkgs/commits?path=<pkg-path>"`, then test whether it has
propagated to the ref the lock node actually follows, its `original.ref`, e.g.
`nixos-unstable`, — `gh api "repos/NixOS/nixpkgs/compare/<newrev>...<fixsha>"
--jq .status` returning `ahead` means the fix is NOT contained in the rev. Fix
reachable from the followed ref: recommend rebase/retry. Fix on master only: say
so in the review body and advise waiting for propagation, or the next
maintenance lock, — a retry today re-locks to the same broken rev.

Parse `flake.lock` as JSON to map input names to nodes. In lockfileVersion 7 the
top-level `root` key is a STRING, the root node's name, so `d["root"]["inputs"]`
raises TypeError — the root's input mapping lives at
`nodes[d["root"]]["inputs"]`, mirrored top-level as `root-inputs`. Suffixed
duplicates, `nixpkgs_2`, `home-manager_2`, are distinct nodes produced by
`follows:` chains, not duplicated or regressed entries — the root's `inputs`
mapping shows which node each root input actually resolves to, e.g.
`flake-parts: flake-parts_2`; two nodes for the same repo moving to
different revs — or
converging onto the same rev — within one lock update is normal. A node being
DELETED from the lock is also normal when the upstream parent dropped that input
at the new rev, e.g. devenv dropping its `cachix` input, — check the parent's
flake at the new rev before flagging a removal as a dropped dependency.

**Manual fix commits stacked on a bot's lock PR.** Renovate maintenance PRs
sometimes carry a hand-written pin commit on top of the bot's commit. Enumerate
the commits before scoping — `gh api repos/<org>/<repo>/pulls/<N>/commits --jq
'.[] | .commit.author.name + " | " + .sha[0:8] + " | " +
(.commit.message | split("\n")[0])'`
— because a pin that cancels the bot's own bump of the same input is INVISIBLE
in `gh pr diff`, head rev equals main's rev, so no hunk appears, and a diff-only
pass misses the change the verdict hinges on. Then verify the pin's claimed
cause before accepting it: compare the pinned repo's relevant subtree between
the old and new revs by diffing git-tree blob listings —

```bash
gh api "repos/<owner>/<repo>/git/trees/<oldrev>?recursive=1" \
  --jq '.tree[] | select(.path | startswith("<dir>/")) | .path + " " + .sha' > a.txt
gh api "repos/<owner>/<repo>/git/trees/<newrev>?recursive=1" \
  --jq '.tree[] | select(.path | startswith("<dir>/")) | .path + " " + .sha' > b.txt
diff a.txt b.txt   # empty = subtree byte-identical between the revs
```

Filter inside `--jq` — a raw recursive-tree dump is megabytes and floods the
capture window. An empty diff proves the pin cannot change the build outcome:
the pin's commit message misattributes the cause, so locate the real trigger
among the OTHER bumped nodes, the failing-drv package-file version diff from the
paragraph above, and say so in the review body — a pin that merely restores
main's rev while the breakage rides a different input is `blocking` when CI is
red at head. Also flag in the body: Renovate rebases immortal PRs and silently
drops manual commits, so a load-bearing pin must be re-applied after every
rebase or moved into the renovate config.
