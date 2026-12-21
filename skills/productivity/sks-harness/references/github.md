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

Landing is `gh pr merge --squash` for a lone PR; a native stack lands
top-first with `gh stack merge` (`sks-land`).

## Move the linked issue's planning status

Every change linked to an issue moves the issue's planning status via
`setIssueStatus` (per-repo ids from `repository.planningStatuses`), read
back after the write — mechanism in `sks-triage/references/issue-close.md`,
lifecycle mapping in `sks-dev`.

## Ruleset-backed trunk

Trunk is `main@origin` and may be protected by rulesets — the classic
branch-protection endpoint reads ruleset-backed repos as unprotected.
