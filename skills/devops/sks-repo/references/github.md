# GitHub Ruleset Bootstrap Commands

Read when probing the account and the target repo, copying the
5-ruleset template, landing the bootstrap PR, or reading the bootstrap
back; the body carries the order and the gates. Org examples (template
repo, scaffold donors, trailer values): `references/shikanime.md`.

- [Probe the account and the target repo](#probe-the-account-and-the-target-repo)
- [Copy the 5-ruleset template](#copy-the-5-ruleset-template)
- [Ruleset call refusals — probe in this order](#ruleset-call-refusals--probe-in-this-order)
- [Empty repo: create main and flip the default branch](#empty-repo-create-main-and-flip-the-default-branch)
- [Open and merge the bootstrap PR](#open-and-merge-the-bootstrap-pr)
- [Read the bootstrap back](#read-the-bootstrap-back)

## Probe the account and the target repo

```bash
# org-member account; the repo probe: first 200 wins across the orgs;
# admin must be true PER REPO; size 0 means empty
gh api user --jq .login
gh api repos/<org>/<name>
gh api repos/<org>/<repo> --jq .permissions.admin
gh api repos/<org>/<repo> --jq .size
```

Org membership does NOT imply repo admin — ruleset create/delete and
ref writes need the per-repo admin permission; an admin on other repos
of the same org can still read `admin=false` here.

## Copy the 5-ruleset template

Fetch each ruleset by id (the list endpoint OMITS `rules` — always
fetch `repos/<org>/<repo>/rulesets/<id>`), strip server fields (`id`,
`node_id`, `source`, `source_type`, timestamps, `_links`,
`current_user_can_bypass`), and POST to the target. The five, in
creation order, with their rule identifiers:

- `Main branch protections` (branch, `refs/heads/main`):
  `required_linear_history` + `required_signatures`.
- `Landing protections` (branch, `refs/heads/main`): `pull_request` with
  `require_code_owner_review`, `require_last_push_approval`,
  `require_extra_approval_for_unattributed_changes`, thread resolution,
  squash/rebase only, 0 required approvals.
- `Enforce branch naming` (branch, `refs/heads/*`, exclude
  main/master/release-*):
  `^(main|(feat|fix|chore|docs|refactor|test|ci|build|perf|renovate)/
  [a-z0-9][a-z0-9._/-]*|release-[0-9]+\.[0-9]+)$`.
- `Enforce tag naming` (tag, `refs/tags/*`):
  `^v[0-9]+\.[0-9]+\.[0-9]+$`.
- `Copilot review for default branch` (branch, `~DEFAULT_BRANCH`):
  `deletion` + `non_fast_forward` + `copilot_code_review`.

Hand-writing a payload instead of copying a template (e.g. the minimal
default-branch variant: `deletion` + `non_fast_forward` with a
`RepositoryRole` `actor_id: 5`, `bypass_mode: always` bypass):
repository rulesets take `conditions` as an OBJECT —
`{"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}}` — not
the array form org-level rulesets use; the array form 422s with
"`/conditions` … is not of type `object`".

Verify by re-fetching each id and byte-comparing
`enforcement`/`conditions`/`rules`/`bypass_actors` against the template.

## Ruleset call refusals — probe in this order

A 404 or 422 on a ruleset POST has four distinct causes; probe in this
order before rewriting the payload:

1. Wrong identity: `gh api user --jq .login`; a second keyring identity
   that cannot see the repo 404s identically to a schema bug.
2. Token lacks the repo: GET the repo under that token — a 404 with NO
   `x-github-sso` response header is plain missing access (an SSO-pending
   grant shows the header).
3. Free-plan private repo (403; org rulesets need Team). Both repo-level
   and org-level ruleset endpoints refuse private repos there.
4. Payload schema (422 names the offending property — usually the
   `conditions` object/array mix).

Related traps:

- Ruleset PATCH 404s with a classic PAT even with `admin:org` —
  update-via-PATCH is denied while POST/DELETE work. Route all ruleset
  changes through delete + recreate.
- `~ALL` on a branch-name ruleset pattern-matches tags as branches: every
  tag push fails with GH013 "Cannot create ref due to creations being
  restricted", because tag names like `v0.1.0` don't match the branch
  regex. `exclude: ["refs/tags/*"]` is rejected ("Invalid target
  patterns"); the fix is to scope includes to `refs/heads/*` and, on the
  tag ruleset, `refs/tags/*`. When replicating from a template repo,
  rewrite these conditions rather than copying them verbatim.
- Never build a `--jq` expression by shell interpolation — a repo name
  interpolated raw into the expression breaks jq parsing, which surfaces
  AFTER the write already succeeded and reads like a failed apply. Print
  the write's id plainly, then verify with single-quoted expressions.
- The ruleset LIST endpoint omits `rules` — fetching the list and
  comparing shows false MISMATCH for everything. Fetch each ruleset by id
  for verification.

## Empty repo: create main and flip the default branch

An empty repo has no `main`; the first pushed branch becomes the default
branch and immediately falls under the default-branch rulesets
(non-fast-forward, deletion) — it can then be neither rewritten nor
deleted. Push the signed "Initial commit" to `feat/bootstrap`, then:

```bash
gh api -X POST repos/<org>/<repo>/git/refs -f ref=refs/heads/main -f sha=<sha>
gh api -X PATCH repos/<org>/<repo> -f default_branch=main
```

Delete the stale branch, then re-push the feature branch on top of the
Initial commit.

## Open and merge the bootstrap PR

Open the PR from the pushed branch with `gh pr create --head
<org>:<branch>`. CI green is necessary but the Landing protections
require an approval from someone other than the last pusher;
`gh pr merge --squash --admin` fails with "New changes require approval
from someone other than the last pusher" even as admin. Only on an
explicit user exception: temporarily delete + recreate the Landing
ruleset with review requirements off (PATCH on rulesets 404s for classic
PATs — use DELETE+POST), merge, then restore the exact template ruleset
and byte-verify. `gh pr view <n> -R <org>/<repo> --json state,mergedAt`
confirms the merge live.

## Read the bootstrap back

```bash
# rulesets: 5, all active, byte-equal to template
gh api repos/<org>/<repo>/rulesets -q '.[] | "\(.id) \(.name) \(.enforcement)"'
# per-id fetch and compare enforcement/conditions/rules/bypass_actors
# CI green on the bootstrap PR
gh pr checks <n> -R <org>/<repo>
# PR merged, tag exists
gh pr view <n> -R <org>/<repo> --json state,mergedAt
gh api repos/<org>/<repo>/tags -q '.[].name'
```
