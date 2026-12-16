# Dependency & Lockfile Bump Review

Load alongside `references/pr.md` for PRs whose diff is dominated by a lockfile,
`pnpm-lock.yaml`, `package-lock.json`, `Cargo.lock`, `uv.lock`, `flake.lock`,
`.terraform.lock.hcl`, a vendored dependency tree, Go `vendor/`, or a GitHub
Actions pin, `uses: owner/repo@<sha> # tag`: the lock is evidence to verify
against, not prose to read line-by-line.

## Procedure

**0 — Staleness check before touching anything.** The already-merged gate and
the same-head gate are owned by `references/re-review-head-movement.md` — run
them before any review work. Bump-specific deltas on top:

- A DISMISSED review does NOT count as coverage — pushes auto-dismiss prior
  reviews, so a dismissed review on a stale head neither blocks nor replaces a
  fresh full pass at the current head.
- On a genuine re-review at a moved head, re-verify every prior finding before
  restating it — a follow-up commit on the branch, e.g. a hand-written
  `chore(vendor): sync` landing on top of renovate's commit, may already have
  fixed the blocking finding. Write the body as re-verified / fixed / still
  standing / new, never restating the earlier pass's findings.
- On a report-only pass for an OPEN PR whose head has not moved, re-verify each
  prior finding against live state instead of restating it: the red-on-PR vs
  green-on-main comparison must use main's CURRENT head sha, `gh api
  repos/<org>/<repo>/commits/main --jq .sha` then `commits/<sha>/check-runs` —
  the sha quoted in the stale review may be several merges behind; a config-
  level finding, e.g. missing `allowedCommands`, must be re-read from main at
  head, not trusted from the prior review; and re-run the byte-for-byte lock
  compare from 2c, since main may have absorbed the bump set in the meantime.
  Report which findings still hold, which main already fixed, and how far behind
  main the head is, `compare/main...<head>`.

**1 — Split the diff.** Scope = manifest changes, reviewable, vs lockfile blob,
evidence only:

```bash
gh pr diff "<N>" -R "<org>/<repo>" > full.diff
# swap the regex for the repo's blob: pnpm-lock\.yaml, Cargo\.lock, vendor\/, ...
awk '/^diff --git/{keep = ($0 !~ /pnpm-lock\.yaml/)}
     {if (keep) print}' full.diff > manifests.diff
```

**2 — Verify the body's claims against the merged lock.** Never trust "this
fixes CVE X" — check what the lock actually resolves:

```bash
SHA=$(gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha)
curl -sL raw.githubusercontent.com/<org>/<repo>/$SHA/pnpm-lock.yaml -o lock-new.yaml
curl -sL raw.githubusercontent.com/<org>/<repo>/main/pnpm-lock.yaml -o lock-old.yaml
grep -oE "^  <pkg>@[^:]*:" lock-new.yaml | sort -u   # every resolved copy
```

A bump only fixes an alert if EVERY resolved copy of the package in the new lock
clears the advisory's `first_patched_version` — including copies the PR never
mentions, optional deps, transitive pins. Grep the whole tree for the package,
not just the touched lines.

Check the reverse direction too: every package the body *names* as pinned must
actually appear in the overrides/catalog diff — a body listing an override key
that isn't in the block is a body bug to flag, not a missing pin. When an
advisory's `first_patched_version` is empty, no bump can close the alert, npm
latest still equals the vulnerable version, — flag the body claim, don't ask for
a pin. Copies still resolving vulnerable may be dev-tree-only, dev-server /
wrangler-style tooling pulls them; confirm with `pnpm audit --prod` before
flagging, or state the prod/dev uncertainty in the finding instead of asserting.

Advisory ground truth:

```bash
# open alerts + vulnerable ranges (severity strings are LOWERCASE here)
# the endpoint rejects ?page= — always use --paginate for >100 alerts
gh api "repos/<org>/<repo>/dependabot/alerts?state=open&per_page=100" \
  --paginate --jq '
.[].security_vulnerability
| [.package.name, .vulnerable_version_range,
   (.first_patched_version // "none"), .severity] | join(" | ")'
# range + first patched
gh api repos/advisories/GHSA-xxxx-xxxx-xxxx --jq '.vulnerabilities[]'
```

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
see step 4's skipped-matrix test, prove the lock yourself: fetch head's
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

**2c — Already-applied no-op check.** A lockFileMaintenance PR is recreated on a
schedule and can go stale: its visible diff is against a stale merge-base, so a
previously merged maintenance PR may have already applied the entire bump set.
Before reviewing bump content, compare the head lock against main's lock byte-
for-byte:

```bash
SHA=$(gh pr view <N> -R <org>/<repo> --json headRefOid --jq .headRefOid)
curl -sL raw.githubusercontent.com/<org>/<repo>/$SHA/<lock> -o head.lock
curl -sL raw.githubusercontent.com/<org>/<repo>/main/<lock> -o main.lock
cmp head.lock main.lock && echo "content no-op"
gh api repos/<org>/<repo>/compare/main...$SHA --jq '{status, behind_by}'
```

Before trusting `cmp`, verify BOTH fetched locks are non-empty, `[ -s head.lock
] && [ -s main.lock ]`: two failed fetches are both 0 bytes and `cmp` reports
them byte-identical — a false no-op. A flaky `gh api ... --jq .content > file`
that writes an empty file while the retry loop keeps going is exactly this
shape; gate every fetch on file size, and cite the compared byte count in the
no-op verdict.

Byte-identical, with compare showing diverged/behind, means the PR is a content
no-op: find which merged commit already applied it, `gh api
"repos/<org>/<repo>/commits?path=<lock>&per_page=5"`, report `important`, and
recommend closing as already-applied instead of reviewing the stale diff as if
it were fresh. A faster proof of the same fact: a head sha equal to a merged
PR's `headRefOid`, `gh pr list --state merged --search "<title>" --json
number,headRefOid`, is the very commit that already landed — the cmp is then
redundant confirmation. When the PR body declares itself immortal, "recreated if
closed unmerged", do NOT recommend a plain close — it will be recreated on the
next schedule; recommend ticking the rebase/retry checkbox so Renovate rebases
onto main, finds an empty diff, and closes the PR itself. Do NOT treat a failing
`renovate/artifacts` "Artifact file update failure" status or a BLOCKED merge
state as evidence of no-op: artifacts can fail as a standing per-repo state on
every maintenance PR, including merged ones — see step 4 for the
`allowedCommands` root cause, and BLOCKED usually just means branch protection
is waiting on a review approval. Only the byte-for-byte lock comparison decides.
Do NOT wait for a red or BLOCKED state to suspect a no-op: a content no-op can
stay MERGEABLE with an all-green check matrix, because the head lock is main's
lock, so green checks there validate main's existing lock, not any bump — say so
in the review body so the greens are not read as endorsement of the stale diff.

**2d — Go module bumps, go.mod / go.sum / vendor/.** The go.sum lines are the
evidence: verify the added `h1:` against the checksum database before trusting
the lock —

```bash
# must match the added h1 lines
curl -s "https://sum.golang.org/lookup/<module>@<newver>" 
```

An unchanged `<module>/go.mod` h1 between patch releases is normal, the module's
go.mod is identical; only the module's own h1 must change. Verify EVERY added
`h1:` line, including transitive deps that move in go.sum without appearing in
the go.mod diff, the bumped module's own go.mod change drags them along, e.g. a
wireguard-go pseudo-version following a tailscale.com patch bump, — a tampered
transitive hash is exactly as dangerous as a direct one. The reverse case is a
broken bump: go.sum gained ONLY the `<module>/go.mod` hash and no `h1:` line for
the new version means the generator never completed the dependency sync, `go mod
tidy && go mod vendor`, — every Go build will die on `go: inconsistent
vendoring`. That is `blocking`, not renovate noise: fetch the missing `h1:` from
the sum.golang.org lookup and quote it in the finding so the fix is copy-paste,
and check `vendor/modules.txt` at head — it will still name the old version,
confirming the unsynced state. In a vendored repo the diff embeds the upstream
source itself — read the vendored diff, not just go.mod/go.sum: an intentional
upstream semantic change, a code path gaining or losing a consistency guarantee,
a fixed self-assignment, earns a `learning` finding so the behavior change is on
record. Before filing it, size the local surface: `grep -rn --include='*.go'
--exclude-dir=vendor -E '<changed symbol|changed option>'` for every API the
vendored diff changes — when the repo's own code never calls the changed
surface, say so in the finding so the reader knows the semantic change cannot
bite this repo. Without a clone, size it remotely: list non-vendor `.go` paths
via `gh api "repos/<org>/<repo>/git/trees/<head-sha>?recursive=1"`, jq-filter
out `vendor/`, then loop the contents API per file and grep for the changed
symbols.

When the vendored diff shows only version-string changes in `vendor/modules.txt`
and no source-file diffs, prove it upstream: compare the old and new revs of
each bumped module's repo, `gh api "repos/<upstream-owner>/<repo>/compare/<old>...<new>"
--jq '[.files[].filename]'`. For a digest
bump the compare endpoints are the shas embedded in the `v0.0.0-<date>-<sha12>`
pseudo-versions — no tags needed. A `golang.org/x/<mod>` module is hosted at
`github.com/golang/<mod>` — point the compare there. If upstream touched only
its own go.mod/go.sum/CI between the revs, the bump is source-identical for this
repo — the only behavioral surface is the modules' own dependency pins; report
as `learning` with the local build+test named as the compatibility evidence.
Check the compare's changed paths against what is actually vendored before
calling an upstream fix a semantic change: `go mod vendor` copies only imported
packages, so a delta confined to the module's `cmd/`, its own binaries, docs, or
CI cannot reach this repo — say so in the `learning` finding so the reader
doesn't hunt for impact. The `## explicit; go X.Y` annotation in
`vendor/modules.txt` tracks the module's OWN language version, not yours — a
bump whose only other effect is moving that number is the same no-op. K8s
staging repos publish per-tag, so compare reports `diverged` with a single
"Update dependencies to vX tag" commit — that is the expected shape, not a red
flag.

Then actually build the head instead of trusting red CI:

```bash
git clone --depth 50 "https://github.com/<org>/<repo>" "<scratch-dir>" && cd "<scratch-dir>"
git fetch --quiet origin "refs/pull/<N>/head:pr<N>" && git checkout "pr<N>"
git rev-parse HEAD   # must equal the live headRefOid — re-read it
# go.mod may require a newer go than installed; auto fetches it
export GOTOOLCHAIN=auto
go build -mod=vendor ./... && go vet ./... && go test -mod=vendor ./...
go mod vendor && git status --porcelain vendor/   # empty = vendor byte-consistent
```

Fetch the PR head into a NAMED ref and check out the ref — never `git checkout
<head-sha>` with a sha read before the fetch: Renovate may rebase the branch
between the two calls, and the shallow fetch then lands on the new tip whose
objects lack the old sha, `fatal: unable to read tree`. If `git rev-parse HEAD`
disagrees with the live `headRefOid`, the branch moved mid-review: re-run the
step 0 staleness check at the new head and re-anchor before trusting any local
result or prior finding.

To prove the vendored content is genuinely upstream — not merely sumdb-
consistent — `git clone --depth 1 --branch <tag>` the module's own repo and diff
every file the PR changed under `vendor/<module>/` against the tag checkout;
byte-identical files rule out tampered vendor content and name the real semantic
delta between old and new versions.

A `--depth` clone lacks the shas quoted in a prior review —
`git diff <old-sha>..HEAD` dies with `bad revision`; `git fetch origin main`
first and diff
`origin/main...HEAD`, the merge-base diff, which is what the PR would merge
anyway.

`GOTOOLCHAIN=auto` is what makes the local proof work exactly when CI cannot:
when CI dies on `GOTOOLCHAIN=local` because go.mod requires a newer go than the
runner image, auto lets the local go download the required toolchain and run the
build/vet/test the red CI never got to. A toolchain gap that blocks CI must not
block your own verification.

When a formatting check, treefmt/gofmt/golines, goes red on a Go bump, run
`gofmt -l vendor/<bumped-module>/` on the head checkout to split the cause:
empty output proves the vendored diff is format-clean, so the formatter itself
broke, read the check log for a toolchain/network error, — do not blame the bump
for a formatter that could not run. Upstream Go code is gofmt-clean by
convention, so a non-empty list here usually means the repo's formatter is
stricter than gofmt, line-length tools like golines, not that the vendor tree is
broken.

**2e — Vendored Go modules.** In a vendored repo the lock is several files that
must agree: `go.mod`, `go.sum`, `vendor/modules.txt`, and
`vendor/<module>/VERSION.txt` when present. Fetch each at the head sha,
raw.githubusercontent or the contents API, and grep the bumped module's version
string — every file must land on the target version; one still on the old
version, usually `modules.txt`, is a broken vendor tree, `blocking`. Added
`go.sum` lines must each carry an `h1:`/`/go.mod` hash; grep added lines for
`git+`/`file:`/unexpected registries. If checks fail with `go.mod requires go >=
X (running go Y; GOTOOLCHAIN=local)`, that is the repo's toolchain gap, not the
bump — prove it via step 4's main-reproduction before flagging.

**2f — GitHub Actions pin bumps, `uses: owner/repo@<sha> # vX`.** The lock is
the pin line itself; the trailing comment names the tag the sha is supposed to
be. Verify the new digest against that tag instead of trusting the comment:

```bash
# "identical" = digest is exactly the tag head
gh api "repos/<owner>/<repo>/compare/<tag>...<newsha>" --jq .status
gh api "repos/<owner>/<repo>/compare/<oldsha>...<newsha>" \
  --jq '.commits[] | .sha[0:8] + " " + (.commit.message | split("\n")[0])'
```

`identical` means a pure digest catch-up with no version jump; `behind` or
`diverged` means the pin moved off the tag line — name which release the digest
actually resolves to. Judge the intermediate commits against what the consuming
workflows actually use from the action, same rule as 2b: a fix on a code path
the invocation drives, e.g. an input the workflow passes via `with:`, is
`learning` with the passing job named as compatibility evidence, not blocking.

On a MAJOR jump, several tags crossed, the release notes' breaking surface is
the checklist — verify each breaking item against the actual invocation, not the
changelog prose: which `with:` inputs the workflow passes, the runner labels, a
node-runtime floor bump only bites self-hosted runners below it; hosted
`-latest` runners clear it, and whether any other workflow consumes the
artifact, grep the tree at head for `download-artifact` or the artifact name.
The major is safe to land when the invocation touches none of the breaking
surface — name the checked items in the verdict body so the verdict reads as
verified, not assumed. When the bump converts a floating tag ref, `@v4`, into a
full SHA pin, call that out as `praise` — supply-chain hardening beyond the
version jump. Cheaper equality check for "is the pin exactly the tag head": `gh
api "repos/<owner>/<repo>/git/ref/tags/<tag>" --jq .object.sha` — equal to the
pin proves it, a pin matching both the major tag and the patch tag resolves to
both. Caveat: for an ANNOTATED tag `.object.sha` is the tag object's sha, not
the commit's — the comparison reads as a mismatch even when the pin is
correct. Deref through the commits endpoint instead: `gh api
"repos/<owner>/<repo>/commits/<tag>" --jq .sha` follows lightweight AND
annotated tags to the commit sha — that is the value to compare against the
pin.

A pin bump that moves the ref to an OLDER sha than the base branch currently
carries — a backward move — bundled into an unrelated PR with no mention in
the body or commit subjects is a disclosure finding (`important`): nothing in
the change requires the older ref, auth and action refs most of all. Revert
the pin hunks or state in the body why the older pin is deliberate.

Sweep the repo for sibling pins of the same action at head before verdicting — a
partial bump silently leaves other workflows on the old rev:

```bash
gh api "repos/<org>/<repo>/git/trees/<head-sha>?recursive=1" \
  --jq '.tree | map(select(.path | endswith(".yaml") or endswith(".yml"))) | .[].path'
# then grep each candidate file at the head sha:
gh api "repos/<org>/<repo>/contents/<path>?ref=<head-sha>" \
  --jq .content | base64 -d | grep -n "<owner>/<action>" 
```

The trees+contents sweep is the remote pin audit when `git clone` fails on DNS
but `gh api` still routes. In the verdict body, name which green check actually
executes the changed action, the job that runs it, so a mostly-skipped check
matrix is not read as blanket endorsement.

**2g — Terraform/OpenTofu provider lock bumps, `.terraform.lock.hcl`.** The
provider block carries two hash kinds: `zh:` entries are the plain sha256 of
each platform zip in the provider's official release — those are the verifiable
set; `h1:` entries are dirhash-of-extracted-tree and cannot be checked without
unpacking the zips. Prove the lock pins genuine upstream artifacts by fetching
the official SHA256SUMS flat file,
`https://releases.hashicorp.com/<provider>/<ver>/<provider>_<ver>_SHA256SUMS`,
one `sha256 filename` per line, and comparing the zh set against the `.zip`
lines' shasums — full match is the terraform analogue of the sum.golang.org
check. The releases *API* JSON, `api.releases.hashicorp.com/v1/releases/...`,
lists build URLs but NO shasums — fetch the flat SUMS file, not the API. A lock
naming `registry.opentofu.org` is still verified this way: the OpenTofu registry
mirrors the same zips. Scope the zh extraction to the bumped provider's block
only — a lock holds several provider blocks and a whole-file regex pulls in the
others' hashes and reports every foreign one as MISSING.

The release notes' breaking changes are the checklist, same rule as 2f's major
jump: grep the repo's `.tf` files at head for the resource types each breaking
item touches, cockpit tokens, k8s pool upgrade policies, etc.. A provider
declared in `required_providers` but with zero resources of the affected kinds
anywhere in the tree cannot be bitten — name the grepped resource types and the
zero-hit result in the verdict body so the approve reads as verified, not
assumed. Confirm the new version satisfies the manifest's `~>` constraint too,
cheap, and it catches a misfiled lock.

**3 — Hunt silent regressions in the lock config sections.** Diff the lock's
`overrides:`/catalog blocks old vs new — a rewrite can drop entries:

- pnpm: `pnpm.overrides` in `package.json` SHADOWS the `overrides:` block in
  `pnpm-workspace.yaml` — adding the former silently drops the latter and
  unrelated packages fall back into vulnerable ranges. The lock's `overrides:`
  section proves which source won. One override source of truth.
- Governance loss: apps hard-pinning a version instead of `catalog:` defeats
  central pinning; if the catalog's caret range already floats to the patched
  version, bumping the catalog is the whole fix.
- Override ranges stopping below the patched floor, e.g. `pkg@<0.35` when the
  fix is 0.35.5, leave in-range copies unpatched — widen the range.
- Cross-major overrides, forcing a dependency two majors past what its parent
  declares, are legitimate CVE closes when the parent only touches a narrow API
  surface — verify the parent's declared range at `curl -s
  https://registry.npmjs.org/<pkg>` and report as `learning`, with a suggestion
  to comment the CVE name beside the override so future readers see why the skew
  exists.

**4 — Cheap correctness signals.** `gh pr checks <N>` green proves the lock
resolves/builds. Lock security scan: added lines must carry integrity hashes;
grep added lines for unexpected registries, `git+`, `file:` URLs.

A red check only blocks if it gates: before flagging, check whether the same
check also failed on a recently merged PR of the same kind, `gh pr checks
<merged-pr>` on the previous lock-maintenance PR, — a status that stays red
across merged PRs is a non-required legacy status, e.g. `renovate/artifacts`,
environmental noise, not a gate.

The same comparison settles a SKIPPED build matrix: if the build checks skip on
every PR including merged ones, the matrix generator finds no flake checks to
build, no CI job validates the lock at all — the greens prove nothing. Say so in
the review body as `learning` so skipped checks are not read as endorsement, and
the local re-resolve from 2b becomes the only real validation.

A failing `renovate/artifacts` whose detail reads "Post-upgrade command 'X' has
not been added to the allowed list in allowedCommands" is a renovate-config bug,
not a broken lock: fetch the config at head and decode from a file, see the
contents-API pitfall below:

```bash
gh api "repos/<org>/<repo>/contents/.github/renovate.json?ref=<head-sha>" \
  --jq .content > cfg.b64
tr -d '\n\r ' < cfg.b64 | base64 -d
```

The usual shape: `postUpgradeTasks.commands` is set without a matching
`allowedCommands`, so
Renovate refuses to run the tasks and artifacts will fail on EVERY future
maintenance PR. Which fix applies depends on which Renovate runs the repo: a
SELF-HOSTED Renovate honors a per-repo `allowedCommands` — extend it with the
refused commands. The HOSTED (Mend) app treats `allowedCommands` as a
global-only option — a per-repo allowlist is ignored, the task is blocked no
matter what the repo config says, and the only fix is to REMOVE the whole
`postUpgradeTasks` block (formatting stays gated by the repo's CI checks);
extending the allowlist changes nothing. The non-schema `postUpgradeTasks`
form (bare `commands`, no `allowedCommands`) is equally inert on the hosted
app. Confirm which app runs before recommending the fix. When the PR body's
rationale quotes a config shape the repo never had, correct the rationale in
the review body even while approving — the verdict stands on the proof, not
the body's history claims. Before calling the ⚠️ banner "expected
noise", check WHAT was refused: if the refused commands are the dependency-sync
commands themselves, `go mod tidy && go mod vendor` in a vendored repo, the
banner is the proof the sync never ran and the committed lock is BROKEN, see
2d's inconsistent-vendoring shape, — the verdict is REQUEST_CHANGES with the
sync fix, not an approve that waves the banner off. Only when the lock is
independently proven in sync is the banner harmless config noise until the
config is fixed. `renovate/artifacts` is a commit STATUS, not a check-run:
`commits/<sha>/check-runs` will not list it, and `gh pr checks` on an already-
MERGED PR may not list it either — when comparing the status across merged PRs,
the pre-existence test, read it per head sha via `commits/<sha>/status`, not `gh
pr checks`. Identify which checks are actually required before judging green:

```bash
gh api repos/<org>/<repo>/branches/<base>/protection/required_status_checks
```

A 404 means the branch carries no protection at all — nothing gates the merge
and every red check is advisory.

The strongest proof a red check is pre-existing: reproduce it on main. `gh run
list -R <org>/<repo> --branch main --limit 5 --json
databaseId,conclusion,headSha` to find a failed run on main's current sha, then
`gh run view <run-id> -R <org>/<repo> --log-failed | grep '<exact error line
from the PR run>'` — the identical line on main proves the PR did not cause it;
report `learning`, name the follow-up, do not block. When main's failing run
exposes NO jobs, `actions/runs/<id>/jobs` returns empty, `gh run view` says
"workflow file issue", main is broken at workflow-parse level — that still
settles pre-existence, but say so precisely instead of claiming an identical
step failure. Also locate WHERE the red job dies relative to the changed step:
if the job fails at an earlier step, grep `--log-failed` for the failing step's
`##[error]` and its `end-action` id, the changed action never executed, so CI
neither validates nor is broken by the bump — record that as `learning`, "the
red check is not this PR; the new pin is also unverified by CI", rather than
leaving the reader to guess which way the red cuts. `--log-failed` dumps huge
logs where every line is `job<TAB>UNKNOWN STEP<TAB>timestamp …` — grep for the
exact error substring, never tail, and never `grep -v 'UNKNOWN STEP'` to cut the
noise: the literal column is on EVERY line, so the filter drops the whole log to
empty. Strip the prefix instead, `sed 's/^.*UNKNOWN STEP\t//'`, or grep the
error substring directly. When a toolchain gap makes CI red on every PR, nothing
can validate any bump, the verdict is COMMENT, not APPROVE — unless you ran the
local build/vet/test/ vendor-sync proof from 2d on the head yourself: that local
proof IS the validation, and then a red that reproduces on main is pre-existing
noise and APPROVE is correct, with the local proof, sum.golang.org match,
build/vet/test pass, `go mod vendor` byte-identical, named in the body so the
approve does not read as ignoring CI. The strongest signal is main itself:
`gh run list --repo <org>/<repo> --branch main --limit 5` plus
`gh run view <main-run> --log-failed` — if the identical failure line, same
task, same exit,
reproduces on main, the red is pre-existing breakage, not this bump; say so
explicitly in the review body so an approve doesn't read as ignoring CI. The
same comparison verdicts the flip direction: the identical check green on main's
current head and red on the PR head proves the PR caused the break — `blocking`,
do not merge until green. Before ruling the flip direction blocking, first
exclude a stale head: if `compare/main...<head>` shows the head behind/diverged
AND the red log's error is in infrastructure the diff never touches, e.g. `go:
download go1.27.3 ... proxy.golang.org ... connection refused` — a nix sandboxed
check cannot network-download a toolchain newer than the head's pinned nixpkgs
ships, and main's own history shows the same red before a recent infra fix
landed there, the red is a stale-base artifact, not the bump — recommend ticking
rebase/retry in the verdict body instead of blocking. The event is still
COMMENT, not APPROVE, while the gate matrix is red: name the local build/sum
verification as the reason the bump itself is clean, so the approve can follow
the rebase instead of the review. When `gh pr checks` flakes, read the matrix
from the API instead: `gh api repos/<org>/<repo>/commits/<head-sha>/check-runs?per_page=100
--jq '.check_runs[] | "\(.name): \(.status) \(.conclusion //
"pending")"'` — run it on main's head sha too for the comparison.

When the red workflow never runs on main, pull_request-only trigger: `gh run
list --branch main` returns only other workflows, main-reproduction is
impossible — cross-PR compare instead: read the same check on the head shas of
sibling open PRs and a recently merged PR, `gh api
"repos/<org>/<repo>/commits/<other-pr-head-sha>/check-runs?per_page=100"`
`--jq '.check_runs[] | select(.name == "<red check>")
| .conclusion'`. A red that also
fails on merged PRs is pre-existing environmental noise — name the emitter's
error and its tracked follow-up in the verdict body. A red that fails on your
branch and current open siblings but passed on a recently merged PR means the
branch predates a merged fix — recommend rebase/retry, do not block. To read one
failing job's log instead of the whole-run dump, use `gh run view --job <job-id>
--log-failed`, job ids come from the check URL or `actions/runs/<id>/jobs`.

**5 — Post** per `references/posting.md` doctrine. Prefer one JSON payload via
`gh api --input`, handles quoted/multi-paragraph bodies and pins `commit_id` to
the head sha:

```bash
gh api -X POST "repos/<org>/<repo>/pulls/$PR/reviews" --input review.json \
  --jq '{id, state, user: .user.login}'
```

Re-check `gh pr view <N> --json headRefOid` immediately before posting: a
synchronize event mid-review moves files, e.g. overrides migrating between
manifests, and every anchor from the old head fails with 422 "Path could not be
resolved" — re-fetch the diff and re-anchor, don't just retry. Before anchoring
an inline comment on an added line, derive the new-side line number from the
hunk header and confirm it by fetching the file at the head sha and `grep
-n`-ing the exact added text — hunk arithmetic miscounts context lines and
silently lands the comment on the wrong line. After posting, confirm every
comment landed via `gh api pulls/<N>/comments?per_page=100` filtered by
`pull_request_review_id`, default page size hides some. A review with NO inline
comments, body-only, e.g. a no-op verdict, appears nowhere in that endpoint —
verify it via `gh api pulls/<N>/reviews?per_page=100` filtered by the review id
the POST returned, checking `state` and `submitted_at`. A POST whose response
dies in a connection-flake window proves nothing either way — read back and
retry on evidence only, per the never-blind-retry rule in `references/posting.md`.

## Pitfalls

- Not every nixpkgs package lives under `pkgs/by-name` — older packages sit at
  legacy layout paths, e.g. `pkgs/development/tools/misc/<pkg>/default.nix`; a
  404 on the by-name path is absence-of-path, not absence-of-package. Try by-
  name first, then the legacy layout. Never enumerate nixpkgs paths from a
  recursive `git/trees/<rev>?recursive=1` fetch to prove a path absent — the
  response is truncated on nixpkgs and silently omits paths, it also matches
  same-prefix packages like auto-patchelf; read the full path, not the first
  hit.
- Unattended webhook sessions block `python3 -c`/`-e` and heredoc `python3 -
  <<EOF` as script execution, and can reject large for-loop one-liners as
  unparseable payloads; parse JSON with `gh api --jq`, standalone `jq` may be
  absent, and for anything needing a loop, write a scratch `.sh` or `.py` with
  write_file and run it via `bash <path>` / `python3 <path>`. The block rejects
  the WHOLE compound command, so `curl`s chained before the blocked script never
  ran — re-fetch their outputs before re-running the script.
- Never interpolate shell variables into a `gh api --jq` expression, e.g. `--jq
  "'$var' + ..."` inside a shell for-loop, — the expansion can yield an
  unparseable jq expression and every iteration dies with `failed to parse jq
  expression`; keep `--jq` static and label output post-hoc (`| sed "s|^|tag:
  |"`),
  or move the whole loop into a scratch `.sh`.
- Formatting churn, reordered catalog blocks, alphabetized entries, inside a
  security PR is diff noise — `nit` it into a separate commit, don't let it bury
  the security diff.
- An out-of-scope major-version CVE, needs a migration, not a bump, is
  legitimately excludable when the body declares it with a follow-up — praise
  the honest scoping, don't force the bump.
- Unattended webhook sessions block recursive delete, `rm -rf`, outright, and
  the block kills the whole compound command — so `rm -rf <dir> && git clone`
  never clones. Clone into a fresh unique directory name instead of cleaning up
  a stale one.
- In `--jq` over `pulls/<N>/reviews`, `.id` is an INTEGER — string-concatenating
  it, `.id + " | "`, fails with "cannot add"; use `[.id, ...] | @tsv` for read-
  backs.
- `gh pr diff --name-only` 406s, `too_large`, on vendored repos — the PR files
  API, `pulls/<N>/files?per_page=100`, still lists names fine; grep it for
  `^vendor/` to test whether a Go bump carried its vendor sync.
- `gh pr checks` green on main + red on PR head for `nix / Checks` with `go:
  inconsistent vendoring` in the `--log-failed` dump = the bump dropped the
  vendor tree; the fix is `go mod vendor` in the PR, and the root cause is
  usually `postUpgradeTasks` lacking `allowedCommands` in renovate.json, the
  artifacts status then fails on EVERY gomod PR — flag it once as important.
- `gh pr checks` rejects `--jq` without `--json` — pipe its plain table through
  the terminal as-is, or switch to `gh run list --json` for programmatic
  filtering.
- In `gh --jq`, `+` is arithmetic, not string interpolation: concatenating a
  numeric field, `databaseId`, `number`, with a string dies with `cannot add:
  number and string`. Emit rows as `[.databaseId, (.headSha[0:8]),
  .workflowName]
  | @tsv` or cast with `tostring`.
- Never judge a build/test by `$?` after piping its output through `tail`/
  `head`/`grep` — `$?` is the pager's exit code, not the compiler's, so a
  failing build prints `EXIT=0`. Redirect to a file and check the exit there,
  `go test ./... > out.log 2>&1; echo $?`, then grep the file for the log. When
  tailing several log files use `tail -n 5` — the bare `-5` shorthand dies with
  `option used in invalid context` on busybox tail given more than one file,
  silently discarding the build output you were reading.
- `gh` can exit 0 with EMPTY stdout during connection-flake windows, observed
  with `gh pr diff` printing nothing while the API was flaking, — a retry loop
  gated on exit code silently accepts the empty result as success. Gate every
  retry on non-empty output AND on the absence of the flake signature,
  `out=$(cmd 2>&1) && [ -n "$out" ] && ! echo "$out" | grep -q "error
  connecting"`, — `gh pr view`/`gh api` intermittently print `error connecting
  to api.github.com` while the very next call succeeds, and treat empty as a
  failed attempt. When the retried value feeds an EXACT equality check, a sha
  compared against the expected head, capture with `2>/dev/null` and validate
  the value's SHAPE, `[ ${#sha} -eq 40 ]`, instead of grepping for the flake
  text: with `2>&1` the error message stays in the variable after the loop
  exhausts its retries, and the equality check then misreads the flake text as
  "the head moved" and aborts a post that was perfectly valid. When
  `raw.githubusercontent.com` fails DNS but `api.github.com` still routes, read
  file contents via the contents API instead: `gh api
  "repos/<org>/<repo>/contents/<path>?ref=<sha>" --jq .content > file.b64` then
  `tr -d '\n\r ' < file.b64 | base64 -d` — the base64 carries embedded newlines,
  and carriage returns on some shells, and bare `base64 -d` dies with `invalid
  input`; strip ALL whitespace, and decode from a FILE, never through a shell
  variable or a helper that re-echoes the payload, command substitution mangles
  the control characters and the decode fails even after `tr`. In Python the
  same shape: `b64decode(''.join(out.split()))`, and gate the decode on gh's
  stderr being empty — a 404 error body base64-decodes to garbage that reads
  like file content.
- Renovate silently re-pushes its own PRs: the digest in the PR title may no
  longer match what the head pins. Before closing a digest PR citing a broken
  rev, re-read the rev the PR actually pins NOW, `pulls/<N>/files` patches, grep
  for the 40-char rev, and re-run the broken-marker check on it — a rev the bot
  swapped in after your review needs its own `ignoreVersions` entry or the bot
  re-proposes it the next day.
- A merge or close call that dies with a gateway error, 502/504 from the front
  proxy, proves nothing — the mutation usually landed anyway. Read back
  `pulls/<N> --json state,mergeCommit` before any retry; same read-before-retry
  rule as review POSTs.
