# GitHub Remote-Branch Sweep Commands

Read when the target is merged remote branches (step 5) or the sweep's
verification reads — the listing, compare, PR-history, delete and read-back
calls live here; not needed at default skill load. The body references each
by step and pitfall.

- [List the remote branches](#list-the-remote-branches)
- [Staleness reads](#staleness-reads)
- [Delete a stale branch](#delete-a-stale-branch)
- [Read the default branch per repo](#read-the-default-branch-per-repo)
- [Read the head date per branch](#read-the-head-date-per-branch)
- [Compare caps and PR-list limits](#compare-caps-and-pr-list-limits)
- [Resolve a head's full PR history](#resolve-a-heads-full-pr-history)
- [Permission-mask delete](#permission-mask-delete)
- [Bot that re-opens PRs on the same head](#bot-that-re-opens-prs-on-the-same-head)
- [Verification](#verification)

## List the remote branches

```bash
gh api repos/<repo>/branches --paginate
```

## Staleness reads

A branch is stale when its head is an ancestor of the default branch — the
compare reports `status=="identical"` or `behind` — or its PR is
closed/merged:

```bash
gh api repos/<repo>/compare/<default>...<branch>
```

Squash-merged branches report `diverged` here (squash rewrites the commit).
Cross-check in this order before classifying:

1. `gh pr list --state all --head <b> --limit 1000` — state MERGED means
   stale.
2. compare `identical|behind` means merged.
3. reverse compare `<branch>...<default>` with `behind_by==0` means fully
   contained.

Only then treat CLOSED (>30d) / no-PR per the body's rules.

## Delete a stale branch

```bash
gh api -X DELETE repos/<repo>/git/refs/heads/<branch>
# or, after a depth-1 clone:
git push origin --delete <branch>
```

## Read the default branch per repo

The default branch name varies (`main`, `master`, `trunk`); read it instead
of assuming — comparing against a hardcoded name marks everything stale on
the wrong base:

```bash
gh repo view --json defaultBranchRef
```

In REST responses the field is `.default_branch` (snake_case);
`.defaultBranch` is the GraphQL name and renders empty in `gh api` jq
filters — an empty default makes every branch compare against "".
`gh api repos/<r> --jq "{}"` renders `{}` — an EMPTY object, not the repo
JSON — so a default_branch read through it is always None and every repo
SCANERRs identically (2026-11-20 classify pass 1: 22/22 "no
default_branch"). Drop `--jq` and parse the raw response in Python.

## Read the head date per branch

The branches LIST endpoint does NOT expose `commit.commit.committer.date` —
`.[] | .commit.commit.committer.date` renders empty for every row, so a
`pushed<7d` guard built on it silently never fires (2026-11-07 classify had
0 pushed<7d hits; the 2026-11-08 apply re-check found 34/84 pending lines
were actually <7d). Read the head date per-branch via the SINGLE-branch
endpoint `repos/<org>/<repo>/branches/<name>` (the field exists there).
Same trap as `.defaultBranch`: a field present on one endpoint may be
absent on the sibling — never assume list and single responses match.

Pre-parse `gh api` JSON defensively: a proxied/rate-limited response can be
a bare JSON string, so `json.loads` succeeds and `[p["state"] for p in pl]`
dies with `string indices must be integers`. Guard with
`isinstance(v, list)` after loads, not just JSONDecodeError.

## Compare caps and PR-list limits

The compare API caps at 250 commits per side; a very long-lived branch
reports `ahead` even when fully merged — cross-check with the PR state
(`gh pr list --head <branch> --state merged`) before deleting.
`gh pr list --head <branch>` defaults to `--limit 30`: a repo with >30
closed PRs silently returns `[]` for older heads, making merged branches
look like no-PR KEEP. Always pass `--limit 1000`.

## Resolve a head's full PR history

`pulls?head=<org>:<branch>&state=all` gives the head's PRs, and
`search/issues?q=org:<org>+is:pr+base:<branch>` gives the PRs stacked on it
**as base**. Deleting a base branch auto-closes every open PR targeting it —
a closed head PR does not make the branch dead.

## Permission-mask delete

REST `DELETE /repos/{o}/{r}/branches/{b}` and `git/refs/heads/{b}` return
404 for a `maintain`-level actor on a non-admined repo — the 404 is a
permission mask, not absence. The repo reports `push: true` and the raw
protocol accepts the same delete: clone the repo (the commit must be in the
local object store), then:

```bash
git push <url> --delete <branch>
```

Read every row back with `branches/{b}` expecting `Branch not found`; a
`204` from the REST path proves nothing when the path itself 404s. Restore
a wrongly deleted head from its recorded sha while the commit is still
reachable, then read the PR back — `mergeStateStatus` and the compare's
`ahead_by` prove the diff survived:

```bash
git push <url> <sha>:refs/heads/<name>
```

## Bot that re-opens PRs on the same head

Renovate re-opens PRs on the same branch head — its branches carry the
`renovate/*` prefix — and a pending `pr-merged#N` line often re-validates
as BLOCKED open-pr#M: renovate pushed new commits and opened a fresh PR on
the same branch after the old one merged (2026-11-07: 12/78 survivors were
exactly this).

## Verification

```bash
gh pr list --state open   # no protected bookmark forgotten,
                          # canonical working copy untouched
gh api repos/<repo>/branches --paginate --jq '.[].name'
                          # deleted branches absent
```
