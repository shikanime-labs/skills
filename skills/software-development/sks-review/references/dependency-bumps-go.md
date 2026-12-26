# Go Module Bumps

Read from `references/dependency-bumps.md` when the diff moves `go.mod`,
`go.sum`, or `vendor/`. Step numbers are the ones of that file.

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
`git+`/`file:`/unexpected registries. If checks fail with
`go.mod requires go >= X (running go Y; GOTOOLCHAIN=local)`, that is the repo's
toolchain gap, not the bump — prove it via the main-reproduction in
`references/dependency-bumps-checks.md` before flagging.
