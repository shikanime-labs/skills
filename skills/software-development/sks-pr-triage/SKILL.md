---
name: sks-pr-triage
description:
  "Use when triaging an existing org PR: labels, assignee, milestone,
  and reviewers; requalify after new commits move the diff; relink the
  Development link when the evidence moved it."
version: 0.5.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - github
      - triage
      - pull-requests
    related_skills:
      - sks-pr
      - sks-triage
      - sks-investigate
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# PR Triage

Triage a PR: fill every metadata
field **empty on the PR** and **derivable from its own content**; never
invent a missing repo value; triage never closes PRs.

Read `references/shikanime.md` when operating in a shikanime org; repo
scope, the default reviewer, and artifact language live there.

## When to Use

- "Triage an existing org PR."
- "Assign metadata (labels, assignee, milestone, project, reviewers)."
- "Link issue ↔ PR."
- "Triage PR #N" — assign all empty, derivable fields on one PR.
- "Requalify PR metadata" — new commits or a reconciliation moved the diff
  since triage; re-derive the labels (step 8).
- A bug-labelled PR's fix citing no root cause gets flagged for
  `sks-investigate` before approving.

Prereqs: `gh` authed vs the canonical org repo; target it directly.

Inputs: `N` PR number; `R`=`OWNER/REPO`, default cwd `origin`, must be under
an org repo per `references/shikanime.md` else ask.

## Procedure

### 1. Fetch

```bash
gh pr view "$N" --repo "$R" --json number,title,body,labels,assignees,\
milestone,reviewRequests
```

### 2. Metadata source of truth

```bash
gh label list --repo "$R" --limit 200 --json name,description
gh api repos/"$R"/milestones?state=open --jq '.[] | "\(.number)\t\(.title)"'
gh project list --owner "${R%/*}"
gh api repos/"$R"/assignees --jq '.[].login'
```

### 3. Decide (apply only if empty + value exists in repo)

type and issue fields are issue-only — skip them on PRs.

- **labels**: match title/body meaning to step-2 list (defect maps to `bug`,
  capability to `enhancement`, docs to `documentation`); add area label from
  touched paths only if it exists. Never invent; drop anything absent from
  the list.

- **assignee**: if none, the org default assignee
  (`references/shikanime.md`) when in the repo's eligible list, else
  `ASSIGNEE=$(gh api user --jq .login)` — always assign; the role is
  participation, not machine-routability.

- **milestone**: which convention applies is an org fact
  (`references/shikanime.md`); apply it, never a hardcoded scheme.

- **project**: if repo boards and the PR unboarded, add it with:

  ```bash
  gh project item-add <number> --owner <board-owner> \
    --url <pr-url> --format json --jq .id
  ```

  This subcommand takes `--owner` + `--url`, NOT `-R`/`--repo`; a
  `--add-project` flag on `gh pr edit` does not exist. Board writes ride the
  identity that owns project scope (`sks-sudo`). Then set Status to the real
  phase (`gh project item-edit`, ids in `sks-project`). A freshly opened PR
  with review requests is `In review`. Then decide EVERY board custom field
  from `gh project field-list <number> --owner <board-owner>`:
  fill when derivable from the PR's content, skip with a named reason when
  human-owned (Size, Estimate, Target date) — decided, never silently
  dropped.

- **reviewers**: if no review requests, request the org default reviewer
  (`references/shikanime.md`) unless they authored the PR — GitHub
  rejects author review requests (422); then another collaborator/team
  member; skip if none works.

### 4. Apply (additive only: `--add-label`/`--add-assignee`, never `--label`)

```bash
gh pr edit "$N" --repo "$R" --add-label "bug" --add-label "area/..."
gh pr edit "$N" --repo "$R" --add-assignee "$ASSIGNEE"
# milestone: typed integer on the ISSUES endpoint, then read back
gh api -X PATCH "repos/$R/issues/$N" -F milestone=<number>
gh pr edit "$N" --repo "$R" --add-reviewer <login>
```

Set the milestone by its **number** from the step-2 milestone list, as a
typed field (`-F`, not `-f`) on the `issues` endpoint — a PR is an issue
there. `gh pr edit --milestone "<title>"` and a string-typed `-f` PATCH
on `pulls` both return success-shaped output while leaving the milestone
unset; the title-matching flag is not reliable. Read the field back after
the write rather than trusting either command's output.

### 5. Link issue ↔ PR (Development metadata)

Derive the issue set from the PR's evidence (body, comments, diff) and make
the Development section hold exactly that set — never a closing keyword in
the body:

```bash
ORG=<org>; REPO=<repo>; N=<PR>; M=<issue>
IDS=$(gh api graphql -f query='{ repository(owner:"'"$ORG"'", name:"'"$REPO"'")
  { i: issue(number: '"$M"') { id } p: pullRequest(number: '"$N"') { id } } }')
IID=$(jq -r .data.repository.i.id <<<"$IDS")
PID=$(jq -r .data.repository.p.id <<<"$IDS")
gh api graphql -f query='mutation { addCloseIssueReferences(input:
  {issueId: "'"$IID"'", pullRequestIds: ["'"$PID"'"]}) { clientMutationId } }'
```

The mutation is issue-side (`issueId` + `pullRequestIds`); select
`clientMutationId` — a `pullRequest{…}` or `issue{…}` payload selection is
invalid on it. A blank/`null` result is the success payload; verify through
the read-back, never retry on silence.

Verify afterward that `closingIssuesReferences` equals the derived set —
not merely non-empty. One call links one issue to many PRs; several issues
link by one call per issue. A link that no longer holds (the PR was
requalified onto another issue, or duplicates one already covered) unlinks
with the same input shape:

```bash
gh api graphql -f query='mutation { removeCloseIssueReferences(input:
  {issueId: "'"$IID"'", pullRequestIds: ["'"$PID"'"]}) { issue { number } } }'
```

Requalification treats the link as metadata like any other: a changed link
set posts a trail comment on the PR — old → new issue set and the evidence
that forced it; relinking without one is a silent metadata edit.

### 6. Verify

```bash
gh pr view "$N" --repo "$R" --json number,title,labels,assignees,\
milestone,reviewRequests
```

Read back **every** class from one call and compare each field to what you
wrote. Labels and assignees land through `gh pr edit`; the milestone goes
through a different endpoint and can silently miss while the others succeed.
A read-back that shows `milestone=null` means triage is not done — fix it,
then re-read, before reporting.

### 7. Reword / body↔diff reconciliation

When asked to **reword** a PR title or body (after force-push, scope change,
or "reword it based on new changes"), never copy the existing body with
touch-ups: it drifts from the code.

1. `gh pr diff "$N" --repo "$R"` — the real diff (source of truth for
   behavior).
2. `gh api repos/"$R"/pulls/"$N"/files --jq '.[] |
   "\(.filename)\tadd=\(.additions)\tdel=\(.deletions)"'` — per-file counts.
3. Re-check each body claim against the diff:
   - **Claim absent from the diff**: delete it (e.g. "added
     `max-parallel: 2`" while `strategy`/`matrix` never changed).
   - **Real fix understated** (e.g. "typo hygiene" while the diff also
     changes port `8080`→`9000`, the actual issue fix): elevate it and link
     the issue (#M).
4. `gh pr edit "$N" --repo "$R" --title "..." --body-file /tmp/pr_body.md`.

Detail and a worked trap: `references/pr-body-reconciliation.md`.

### 8. Requalify after new commits

New commits void more than review — they can void the metadata. After a
force-push or scope change, re-run steps 2–6 over the new diff: a diff that
outgrew `documentation` takes the label its paths now justify, an area
label follows the moved files, the step-7 reconciliation feeds label
derivation the same way the original triage did, and the step-5 link is
re-derived when the evidence moved it — stale unlinked, current added,
same trail-comment rule. Changed fields post a
trail comment on the PR — field, old → new, and the commit or diff hunk
that forced it; a requalification without the comment is a silent
metadata edit.

## Verification

```bash
gh pr view "$N" --repo "$R" --json number,title,labels,assignees,\
milestone,reviewRequests
# Development link to the issue present (closingIssuesReferences non-empty)
gh project item-list <number> --owner <board-owner> --limit 200 --format json \
  --jq '.items[] | select(.content.number == <N>)'
# board read-back: every custom field on the card is decided — set, or
# skip recorded with its reason; unset-and-unnamed fails triage
```

## Repo-specific notes

Read `references/cloud-pi-native.md` when triaging a PR in a
cloud-pi-native repo (French triage output, quality-gate checks).

## See also

- `sks-triage` — the scope-level umbrella: repo/org sweeps.
- `sks-investigate` — root-cause research before any fix.

## Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per
work item (gate, review round, investigation phase, issue, or hypothesis
check; one plain entry for a single short action), marked complete only
when the item's gate has passed and the read-back confirms it, and marked
skipped with a reason when the item does not apply — the todo list is the
execution record; status prose only reports outcomes.
