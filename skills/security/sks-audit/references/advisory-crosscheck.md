# Advisory Cross-Check

`references/advisory-crosscheck/scripts/sweep-advisory-crosscheck.py`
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

Deep-dive commands: read `references/advisory-crosscheck/advisory-crosscheck.md`
when investigating a finding, filing, or running the synthetic
reproduction eval.
