# GitHub Environment Probes

The `gh` probes and commands the environment assumptions name — identity
and permissions, org repo enumeration, landing, the planning-status
write. Not needed at default skill load; read it when running the
assumption probes before a unit, or when a step names one of these
commands.

## Probe identity and permissions before work

Probe identity and permissions before work — the login, and the repo's
push permission alongside its triage permission:

```bash
gh api user --jq .login
gh api repos/<org>/<repo> \
  --jq '{push: .permissions.push, triage: .permissions.triage}'
```

`triage: false` rejects every issue-metadata write class, each with a
different misleading error: delegate the writes to the identity with
rights and report a blocked sweep, never a field-by-field retry.
`sks-triage` → `references/write-permissions.md` is the canonical home
for the probe and its false case.

## Enumerate the org's repos

Org-wide sweeps skip archived and empty repos:

```bash
gh repo list <org> --json name,isArchived,defaultBranchRef
```

Intersect `search/issues?q=org:` counts with that filtered set — the
search API has no archived filter and counts archived repos.

## Landing commands

Landing is `gh pr merge --squash` for a lone PR; a native stack lands with
`gh stack merge` on its top PR (`sks-land`).

## Move the linked issue's planning status

Every change linked to an issue moves the issue's planning status via
`setIssueStatus` (per-repo ids from `repository.planningStatuses`), read
back after the write — mechanism in `sks-triage/references/issue-close.md`,
lifecycle mapping in `sks-dev`.

## Ruleset-backed trunk

Trunk is `origin/main` and may be protected by rulesets — the classic
branch-protection endpoint reads ruleset-backed repos as unprotected.

## API budget fallback

Load this when any `gh` call reports a rate limit — usually mid-flow, when the
fleet's cron jobs have shared the account's hourly GraphQL budget down to zero.

Check the bucket: `gh api rate_limit -q .resources.graphql.remaining`. While it
is exhausted, stay on REST, which has its own budget.

### REST fallback

- issue: `gh api repos/<org>/<repo>/issues --input <json>` with `title`,
  `labels`, `body`
- PR: `gh api repos/<org>/<repo>/pulls --input <json>` with `title`,
  `head` as `owner:branch`, `base`, `body`, `draft`
- merge: `gh api repos/<org>/<repo>/pulls/<N>/merge --method PUT
  --input <json>` with `merge_method: squash`, `commit_title`,
  `commit_message`; the admin bypass applies to the authenticated account
  exactly as `--admin` does
- Development link: GraphQL-only — retry `addCloseIssueReferences` once the
  window rolls, or close the issue deliberately with the merge sha instead

### Budget traps

A `gh issue create` that dies on its label fetch may have created the issue
already: list open issues by title before retrying, or you file a duplicate.

Bulk reads are the usual self-inflicted cause: `gh project item-list` over a
2000+-item board can consume enough of the hourly budget that the
verification read trips the limit within the same hour. Verify a single
board card from the item id kept in the `item-add` response instead — one
GraphQL node query, no listing. That path still needs budget: with the
hourly pool exhausted, even a single-node query is limited — wait for the
reset, then read back. Board visibility is identity-scoped on
cloud-pi-native: project graphs return NOT_FOUND / empty under an account
without board access, which reads exactly like deletion. Conclude
"deleted" only from a read under the account that can see the board (on
console, `shikanime`); never from an empty response elsewhere.
