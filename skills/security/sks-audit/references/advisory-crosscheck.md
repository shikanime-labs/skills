# Advisory Cross-Check

`scripts/sweep-advisory-crosscheck.py`
implements the surface; run it with `GH_TOKEN` set and proxies unset
(`unset HTTPS_PROXY https_proxy`). It is the permission-independent
`sks-audit`: depth-1 clone each repo, parse its
lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `bun.lock`,
`go.mod`, `Cargo.lock`; `flake.lock` is recorded, never matched),
pull advisories per ecosystem over an explicit published window,
and intersect pinned versions against vulnerable ranges locally.

Exact pull (measured 2026-12-02): `gh api --paginate -X GET
advisories -f ecosystem=<ecosystem> -f
published=<YYYY-MM-DD>..<YYYY-MM-DD>` — the `published=last-month`
literal 422s and a leading-slash path 404s. Default window is 365
days. Ecosystem names are the API's, not the manifest's: `Cargo.lock`
maps to `rust` (the `cargo` token 422s) and bundler maps to
`rubygems`. Bare-package `affects=` queries do not scale
(`console` alone pins ~3300 packages), hence per-ecosystem pull
plus local intersection.

Every repo prints one verdict line — `status=clean`,
`status=finding`, `status=no-manifest`, or `status=error` — and
`clean` requires a manifest was actually parsed, so a quiet read
is never a clean surface. Record per finding: repo, package,
installed version, GHSA/CVE, severity, vulnerable range,
first-patched version, manifest path. Dedup on
`repo+package+advisory`.

Filing goes to the affected repo when the identity holds triage
there; on a pull-only repo the finding prints `unfiled:` with the
permission reason and this surface never fakes a filing — the
unfiled list is reported on shikanime-labs/manifests#3221.
Read-only posture: this surface files findings, it bumps nothing;
dependency remediation is `sks-fastlane` territory.

Completion check: `sweep: N repos enumerated` where N is the whole
org (76 for cloud-pi-native at first run), each repo carrying a
verdict line.

## Pitfalls

- `published=last-month` 422s; explicit
  `published=YYYY-MM-DD..YYYY-MM-DD` only
- `ecosystem=cargo` 422s; match `Cargo.lock` under `rust`
- A truncated advisory pull makes manifest repos look clean —
  the per-ecosystem counts print on the `advisories:` line;
  reconcile them before trusting `status=clean`

Deep-dive commands: read `references/advisory-crosscheck.md`
when investigating a finding, filing, or running the synthetic
reproduction eval.

## Advisory Cross-Check (deep dive)

Permission-independent dependency-advisory surface: pin
intersection against the public GitHub Advisory Database. The
native dependabot/code-scanning alert endpoints need repo triage
or security-manager permission; where the audit identity is
pull-only (all 76 cloud-pi-native repos at the 2026-10-30 sweep,
228 of 231 probes 403/404), those endpoints answer 403/404 and the
surface reads blind. This cross-check needs no repo permission:
clones are public reads and the advisory DB is public.

## Vantage and reads

- Clones: `git -c credential.helper='!gh auth git-credential'
  clone --depth 1 https://github.com/<org>/<repo>.git <dir>` —
  depth 1 only, deleted after the run (automata disk is tight).
  An empty repo (409 on clone, e.g. `image-promotions`) records
  `status=error` with the git reason, never a clean verdict.
- Advisory pull: `gh api --paginate -X GET advisories -f
  ecosystem=<ecosystem> -f published=<YYYY-MM-DD>..<YYYY-MM-DD>`.
  No leading slash on the path (404s through `gh`), no
  `published=last-month` literal (422). The `ecosystem:package`
  `affects=` form returns empty against this API; bare-package
  queries do not scale, so pull per ecosystem and intersect
  locally.
- Manifest set: `package-lock.json`, `pnpm-lock.yaml`,
  `bun.lock` (npm), `go.mod` (go), `Cargo.lock` (rust API
  ecosystem — `cargo` is not a valid token), `flake.lock`
  (recorded as a manifest, never matched: no GitHub Advisory DB
  ecosystem covers Nix pins). Bundler `Gemfile.lock` maps to the
  `rubygems` API ecosystem if a manifest reader is added.
- Version ranges: advisory `vulnerable_version_range` clauses
  (`<`, `>=`, `=`, `||` unions) are evaluated with a stdlib
  version comparison, prerelease-aware. A range the parser
  cannot read counts as unknown and prints an `observation:`
  line; it never silently passes as clean.

## Filing

- Dedup first: `gh issue list -R <repo> --state open --search
  "<GHSA> <package>"` — a title already carrying the GHSA is
  tracked, never re-filed. Issue reads work pull-only; writes
  do not.
- Probe once: `gh api repos/<owner>/<repo> --jq
  .permissions.triage`. `true` → file in the affected repo.
  `false` → the finding is `unfiled` with the reason
  `permission triage:false on <repo>`, reported on
  shikanime-labs/manifests#3221. Never fake a filing, never
  retry-loop a 403.
- Identity: `repo+package+advisory` (lowercased package). pip
  names normalize per PEP 503 (`-_.` runs collapse, lowercase)
  before matching.

## Baseline (first live run, 2026-12-02)

76 cloud-pi-native repos enumerated: 14 with manifests at the
2026-10-30 tree sweep (`console`, `socle`, `documentation` on
pnpm; eleven plugin/prototype repos on package-lock), 62
`no-manifest`, zero go.mod/Cargo.lock/flake.lock/bun.lock in the
org. The live report is attached to manifests#3221; per-repo
verdicts and any findings come from that run, not from this
file.

## Synthetic-reproduction eval

The staged fixture procedure (`sks-review`
`references/toolchain.md`) builds two throwaway local repos (a
package-lock pinning a known-vulnerable version, a repo with no
manifest) plus a fixture advisory file, runs the sweep offline
end to end, and asserts the vulnerable pin flags, the safe pin
stays clean, the manifest-less repo records `no-manifest`, and
both clones/state land only in scratch. No network, no filing.
