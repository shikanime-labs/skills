# Renovate Pass

The dependency half of maintenance: a landing pass over open dependency PRs
across the org's repos. Load this file when landing dependency PRs. For
this fleet's landing mechanics, gh CLI quirks, and known red classes, see
the last section of this file.

Every PR with green checks on its exact head lands; everything else gets one
reported line with its blocking reason. Red-for-days PRs become summary
issues. Landing runs only on the operator's explicit go-ahead; without
one, every PR is reported and none is merged.

## Procedure

1. **Enumerate.** Drop archived and empty repos in the query:
   `gh repo list <org> --limit 100 --json
   nameWithOwner,isArchived,defaultBranchRef --jq '.[] | select(.isArchived
   | not) | select(.defaultBranchRef != null) | .nameWithOwner'` per org,
   then `gh pr list -R <repo> --author app/renovate --state open --json
   number,title,headRefName,updatedAt,statusCheckRollup`. Completion check:
   every non-archived repo scanned, every open PR recorded.

2. **Triage per PR.** Green checks on the exact head → eligible. Red → read
   `gh pr checks <n>` and the failing job's first error lines
   (`gh run view <run> --log-failed`). Stalled, no check runs → re-arm per
   repo quirk. Behind `main` with a conflict → drop from this pass; renovate
   rebases those itself.

3. **Land eligible PRs.** With the operator's explicit go-ahead:
   `gh pr merge --squash --match-head-commit <sha>` after the human gate
   (the yorha-operator token is push-only — `--admin` is not available).
   Never merge past a red required check or a stale head — a head sha
   that moved after the checks ran is re-checked, never merged. A
   scheduled run has no go-ahead: it lists the ready PRs with links and
   merges nothing. "merge all renovate" is the explicit go-ahead form.
   A lock file update needs a real image build first, since PR checks may
   skip it. If the operator
   merges first, a later `gh pr merge` returns "already merged" — convert
   to the retroactive audit (mergedBy, (#N) backref, main CI on the merge
   sha).

4. **Report the rest**: one line per PR — repo, number, update, check state,
   blocking reason.

5. **Escalate chronic reds.** Red 3+ consecutive days on the same error: one
   summary issue in that repo (`sks-issue`) with the error pattern, assigned
   `yorha-operator` where eligible — always (participation role). Check the
   chronic-red trackers (last section) first; an open tracker
   means no new issue.

## Ecosystem payloads

What the bump must carry, and the gate that proves it. A manifest bump whose
lockfile the repo commits but the PR omits is not landable: regenerating the
lockfile is part of the change, never a CI-side accident.

| Ecosystem         | Bump rides                        | Land only when                            |
| ----------------- | --------------------------------- | ----------------------------------------- |
| nix               | `flake.lock` input rev, `nix fmt` | affected outputs still evaluate           |
| npm / pnpm        | lockfile + `package.json`         | lockfile moved with it; install + build   |
| cargo             | `Cargo.lock` + `Cargo.toml`       | lockfile in the same PR                   |
| gomod             | `go.sum` + `go.mod`               | lockfile in the same PR                   |
| python (uv)       | `uv.lock` + `pyproject.toml`      | lockfile in the same PR                   |
| github-actions    | the pinned SHA, version comment   | SHA changed, never a tag                  |
| helm / OCI        | the digest                        | digest is real, not a floating tag        |
| terraform         | `.terraform.lock.hcl`             | provider lock rides the version change    |

## Org config

No org-level preset: each repo carries its own `renovate.json` — the catalog
repo uses `config:best-practices` + `security:openssf-scorecard`, `nix`
enabled, and `postUpgradeTasks: nix fmt`. `renovate/` and `artifacts/` status
checks are non-required legacy statuses: ignore them when judging green. CI
skips draft PRs in `machines`, so a stalled draft is readied (`gh pr ready
<n>`), not reported stuck.

## Pitfalls

- Green must be green on the CURRENT head sha; a green run on an older sha is
  stale — re-check after any renovate rebase.
- Never hand-rebase a renovate branch: renovate rebases its own; manually
  rebasing invites a tug-of-war. Drop and report instead.
- A red required check is a gate doing its job: surface it, never force past
  it. `--admin` covers the approval gate only.
- Landing without the human gate is the classic failure: no standing policy
  and no explicit go-ahead means the pass reports only.

## Renovate Fleet Pass — Landing Mechanics

Fleet-specific detail for the recurring renovate landing pass across
`shikanime-labs`, `shikanime-studio`, and `cloud-pi-native`. Load alongside
`renovate.md`.

### Judging green with `gh pr checks`

- The legacy non-required status is named `renovate/artifacts` — filter by
  the `renovate/` and `artifacts/` PREFIXES, not the bare names, or every
  PR reads red on a non-required status.
- `--json bucket` reports non-run checks as `skipping` (the `nix / Packages`
  leg, `CodeRabbit`, `apply`): green = no `fail` and no `pending` bucket.
  `skipping` is fine; a `!= pass` filter is wrong and blocks every PR.
- `gh pr view --json statusCheckRollup` carries null-named legacy entries:
  filter `select(.name != null)` when judging green or every PR reads
  PENDING.
- `gh pr checks` exits non-zero when any check is red but still prints the
  table/JSON on stdout: capture stdout regardless of rc, or a scan wrapper
  that retries on rc!=0 silently drops every red PR's check data (all PRs
  then read "zero checks").
- `gh pr checks --json` has no `details` field (name, bucket, link,
  description, completedAt state) — an unknown field kills the whole query
  with rc!=0, which the same retry wrapper swallows.
- Renovate PR subjects (`Lock file maintenance`, `Update module ...`)
  naturally pass Gate 5 (no conventional prefix, capitalized, no period);
  the title-parity check compares against `commits[0].messageHeadline`.
  The sks-land jq Gate 5 one-liner breaks when passed through python
  subprocess (gojq escaping of `test("...")` dies on `^`) — re-implement
  the same rules in python `re` instead of fighting the quoting.

### Landing mechanics

- The yorha-operator token is push-only (admin=false) on shikanime-labs
  repos: `--admin` is NOT available. Plain
  `gh pr merge --squash --match-head-commit` lands fine after
  yorha-operator self-approves on repos whose ruleset lacks a
  code-owner/required-status rule (actions, colemak, dashboards, skills,
  xqbit, tailscale-gateway, machines — all verified 2026-11/12).
- Renovate PRs are authored by the renovate bot, so yorha-operator can
  directly `gh pr review --approve` them (code-owner via
  `@shikanime-labs/core`) — no verbal-lgtm detour needed; approval binds to
  the head and flips mergeStateStatus to CLEAN when it was the only missing
  gate.
- yorha-operator's OWN `learning:` inline review comments on a renovate PR
  leave required_review_thread_resolution unsatisfied after a re-approval
  (tg#117): resolve self-authored threads via GraphQL `resolveReviewThread`
  (thread id from `reviewThreads(first:N){nodes{id isResolved}}`), never a
  foreign reviewer's; then mergeStateStatus flips BLOCKED→UNSTABLE and
  plain `--squash --match-head-commit` lands.
- A required status check no workflow emits on PRs (e.g. a push-only
  `release` job registered as required — dotfiles #66) makes a PR
  unmergeable even with `--admin` (REST 405 "is expected"). `--admin`
  bypasses approvals/rulesets-with-bypass-actors, never a missing required
  check. Escalate as an issue; do not retry. dotfiles #63 confirms the
  `release` wall still blocks every landing there even with everything else
  green — the merge attempt fails GraphQL `Required status check
  "release" is expected` even with --admin. The requirement is invisible
  to the yorha-operator token: all 5 repo rulesets enumerated (only Landing
  protections carries required_status_checks, contexts = the two nix
  Checks), `/branches/main/protection` 404,
  `/orgs/shikanime-labs/rulesets` 404 even with admin:org scope. Org-owner
  web-UI action needed; do not re-audit from this token, evidence already
  posted on #66.
- The ruleset LIST endpoint returns `rules: [null]` stubs — GET each
  ruleset id for real `required_status_checks`.
- GraphQL numeric vars need `-F` not `-f` (`pr: Int!`); the query flag is
  `-f query=...` — `-f q=...` dies with "A query attribute must be
  specified".
- The operator (shikanime) merges green renovate PRs the moment
  yorha-operator's approval lands — a `gh pr merge` then returns "already
  merged" minutes later. Not a failure: convert to the retroactive audit
  (mergedBy, (#N) backref, main CI on the merge sha).
- Renovate re-creates lock-file-maintenance PRs within minutes of a merge
  (new number, same branch name), so guard branch teardown with an
  open-PR-on-that-branch check before deleting. A fresh renovate PR can
  reuse the same branch name within minutes (manifests 3541 reused
  renovate/...gitea-mirror-3.x 1 min after #3540 merged), so an
  unconditional branch delete strands the new open PR's base. The
  branch-exists + open-PR-on-branch guard is mandatory on xqbit,
  identities, and tailscale-gateway (xqbit#57, identities#84, tg#119).
- Renovate auto-CLOSES superseded PRs mid-batch (rebase collapses
  duplicates): a CLOSED-not-MERGED target during a batch (manifests
  #3503/#3515) is renovate itself — check `timeline closed actor`, not a
  landing failure.
- devlib and skills renovate squashes legitimately carry only the renovate
  co-author trailer (repo precedent #460-462, #606) — a missing Automata
  trailer on a bot-merged renovate squash there is convention, not a
  defect.
- Stale-base reds (fix already on main: toolchain overlay, rumdl MD076,
  etc.): tick the PR body's `- [ ] <!-- rebase-check -->` box via
  `gh pr edit --body-file` — renovate rebases within ~1 min, checks re-run
  on the new head, then land on the fresh head (verified on skills#641,
  tg#99, xqbit#46). On a stale/no-op lock-maintenance PR (tg#119) the tick
  makes renovate rebase within ~5 min and the rebased head can become a
  REAL refresh (devenv+nixpkgs revs) rather than the no-op — re-judge green
  and land on the fresh head, don't close the original no-op verdict.
- `gh project item-add` on board 6 fails for yorha-operator
  (AddProjectV2ItemById permission) — report stranded items, do not retry.
- Alchemy bumps in machines are NOT host consumables — comin/compliance
  proof is the Release workflow green on the merge sha; the actual deploy is
  out-of-band, run by hand with `alchemy deploy`. Check the provider's
  breaking-changes list against repo usage (code search) before approving.

### gh CLI quirks

- The local proxy `127.0.0.1:8899` can die mid-session: gh then fails every
  call with `proxyconnect tcp ... connection refused` or
  `error connecting to api.github.com`. Unset
  `HTTPS_PROXY`/`https_proxy`/`HTTP_PROXY`/`http_proxy` for direct egress
  and retry-loop every call.
- Long gh-heavy scripts exceed the 600s foreground cap: run them as
  background processes and poll with `process_manage wait`.
- `gh api .../commits --limit N` is not a flag — use `?per_page=N`; same
  for `gh run list` which takes `--limit`, not `--per-page`.
- `gh repo list --json archived` fails — `archived` is not a valid field
  there; enumerate via
  `gh api --paginate orgs/<org>/repos?per_page=100 --jq
  '.[]|select(.archived|not)|.full_name'`.
- `gh run list --jq` uses built-in gojq WITHOUT `--arg` support —
  interpolate the SHA directly into the expression string
  (`--jq "select(.headSha == \"$SHA\")"`).
- Passing a `--jq` expression through python subprocess argv: do NOT wrap
  the filter in literal single quotes — gh's embedded gojq receives the
  quotes and dies with `unexpected token "'"`. Pass the bare filter string
  as its own argv element.

### Known red classes

- tailscale-gateway gomod PRs cannot go green until #113 (renovate
  allowedCommands) lands: vendor/go.sum drift is systematic, not per-PR.
  skaffold `go: invalid package ""` (tg#102, also xqbit) reproduces on
  main — pre-existing, never a landing blocker but also never green:
  report, don't merge.
- devenv pre-commit carries a flake-age guard: nixpkgs input older than 30
  days fails `checks.*.pre-commit` on EVERY branch off a stale lock,
  regardless of the bump's content (dashboards #92 read red on "The nixpkgs
  input is 31 days old" while the diff was one workflow line). The fix is
  the lock refresh PR, not the action PR: report such reds as
  pending-rebase-on-lock-refresh, do not file a new issue and do not rebase
  — rebasing onto the same stale lock re-fails.
- manifests lock-file-maintenance reds (e.g. #3523) on a NEW error class
  since ~2026-11-27: devenv option
  `perSystem.*.devenv.shells.default.renovate` does not exist — the locked
  devenv is older than the repo's devenv.nix renovate block, so every
  skaffold/nix leg fails eval. Same fix shape as the flake-age guard:
  needs the lock refresh to land with a newer devenv, not a rebase;
  report, do not file a new issue per occurrence.
- machines cua digest bumps (e.g. #1868 → 3ba6c9d) fail on cua-driver
  0.73.0 cargo build (exit 101): zstd-sys cannot find libzstd via
  pkg-config — the new release added a zstd dep the derivation lacks.
  Repo-side fix (add zstd nativeBuildInput), not renovate's; report until
  3 days red, then one summary issue.

### Chronic-red trackers

Check these BEFORE escalating a new summary issue:

- machines #1743 = patchelf 0.15.2 cascade reds lock maintenance #1729
  (upstream hermes-agent patch skew vs reverted nixpkgs; failure class
  re-confirmed 2026-12-03 —
  patchelf-fix-executable-header-load-overlap.patch hunks #1/#2 FAIL at
  src/patchelf.cc 543/576; #1743 still open, no new issue needed).
- dashboards #88 = zizmor build reds lock refresh #86, which in turn keeps
  #92 red via the flake-age guard (RESOLVED 2026-11-29: #86 and #92 both
  MERGED, #88 CLOSED).
- tailscale-gateway #113 = Mend allowedCommands gap blocks all gomod bumps
  (#106, #112).
