# CI failures

Enumerate per org with `gh repo list <org> --limit 100 --json
nameWithOwner,isArchived,defaultBranchRef`, dropping archived repos and
repos without a default branch; then per repo
`gh run list -R <repo> --status failure --created
">$(date -d '-24 hours' '+%Y-%m-%d')"`.
Excludes renovate PR checks (owned by `sks-maintenance`:
`sks-maintenance` references/renovate.md), draft-PR CI skips, and flakes that
passed on rerun. Record run URL, failing job, first error lines and head sha; a
scheduled failure with zero code changes is an infra finding, not a code
bug. Fastlane scope: trivial CI fixes — yaml fix, action pin,
typo.

Completion check: every repo enumerated, every trailing-window failure
recorded. File one issue per repo+workflow pair.
Pitfalls: `--created` filters on creation, so a failure that started 25h ago
vanishes from the window — sweep the union of creation time and `updatedAt`
when precision matters; `--log-failed` returns empty while sibling jobs still
run, so fall back to `gh api repos/<repo>/actions/jobs/<id>/logs`;
`--limit 100` silently truncates bigger orgs, so page with `--paginate`.

Deep-dive commands: the deep-dive section below covers a required check that is
red when the fix is not obvious.

## CI Failures (deep dive)

- Orgs: `shikanime-labs` and `shikanime-studio`.
- Failures file in the repo where they failed; assignee `yorha-operator`
  where eligible — always (participation role).
- Console quirk (`cloud-pi-native/console`): push branches touching only
  `apps/server` run no CI — re-arm with
  `gh workflow run workflow-continuous-integration.yml --ref <branch>`.
- Draft-PR CI skips are normal on machines (`nix`/`skaffold` jobs skip draft
  PRs; `gh pr ready <n>` arms them) — not failures.
- Renovate PR checks belong to `sks-maintenance` (`references/renovate.md`);
  drop them here.
- Fastlane merge mechanics and receipt comment are `sks-fastlane`'s.
