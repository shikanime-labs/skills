# GitHub Issue Commands

Read when an `sks-issue` step names a GitHub read or write — the
authentication check, the duplicate search, the create command with its
type label, the label list, comments, the issue-template locations, the
issue-type write, a not-planned close, and the verification read-back; not
needed at default skill load. Org conventions stay in
`sks-harness` `references/shikanime.md` and this skill's
`references/cloud-pi-native.md`.

## Contents

- [Authenticate](#authenticate)
- [Search for existing issues (step 0)](#search-for-existing-issues-step-0)
- [Create the issue with its type label (step 1)](#create-the-issue-with-its-type-label-step-1)
- [Post findings as a comment (step 2)](#post-findings-as-a-comment-step-2)
- [Issue templates](#issue-templates)
- [Issue type and clone-free writes (step 3)](#issue-type-and-clone-free-writes-step-3)
- [Close as not planned (step 4)](#close-as-not-planned-step-4)
- [Verification read-back](#verification-read-back)
- [Board card check](#board-card-check)
- [Clone-free field writes](#clone-free-field-writes)

## Authenticate

Prereqs: `gh` authenticated to the target repo; target it directly.
`gh auth status` clean.

```bash
gh auth status
```

## Search for existing issues (step 0)

Search before creating to avoid duplicates — open and recently closed:

```bash
gh issue list --repo <org>/<repo> --state all --search "<keywords>" --limit 10
```

## Create the issue with its type label (step 1)

Bug: `--label bug`. Feature: `--label enhancement`. Verify repo labels
first:

```bash
gh label list --repo <org>/<repo> --limit 100
```

```bash
gh issue create --repo <org>/<repo> --title "<summary>" --label <type> \
  --body-file <file> --type <TypeName> --assignee <login> \
  [--milestone "<title>"] [--blocked-by <N | full-issue-URL>]
```

`--type` sets the issue type at creation (read back with
`gh issue view <N> --repo <R> --json issueType`); `--blocked-by` records
the dependency on the blocked item at creation — a cross-repo blocker
takes the full issue URL, and the edge reads back at
`gh api repos/<R>/issues/<N>/dependencies/blocked_by`.

## Post findings as a comment (step 2)

Root-cause / investigation findings go in a comment, never in the body.
Cite concrete evidence (the exact `- old` → `+ new` diff lines, or command
output), not prose summaries.

```bash
gh issue comment <N> --repo <org>/<repo> --body-file <file>
```

## Issue templates

Query the repo before writing the body and use whatever template GitHub
presents: `.github/ISSUE_TEMPLATE/`, `.github/ISSUE_TEMPLATE.md`, or a bare
`ISSUE_TEMPLATE*` at the repo root, then the org `.github` repo when the repo
ships none (probe and fetch owned by `sks-edit` `references/github-text.md`).
Typed forms (`.yml`) render each field label as a heading. Cross-check the
form's `labels:` against `gh label list` before flagging or passing a label.
`blank_issues_enabled: false`: never bypass a form with a blank body;
questions route to Discussions, not issues.

## Issue type and clone-free writes (step 3)

Clone-free field writes: `gh issue create` prints the issue URL and has no
`--json` flag — parse the number from the URL. The type is set at creation
with `--type <TypeName>`; retyping an existing issue needs the GraphQL
write, `updateIssueIssueType(input:{issueId, issueTypeId})`, with `issueId`
from `gh api repos/<R>/issues/<N> --jq .node_id` and `issueTypeId` read from
a sibling issue of the DESIRED type — a same-repo sibling can carry any
type, so copying the first sibling's id sets that sibling's type, not
yours; read the type back with
`gh issue view <N> --repo <R> --json issueType` (outside a Git checkout,
pass `--repo` or the command cannot resolve the repository).

## Close as not planned (step 4)

The flag value is the literal string `"not planned"`; the API state reads
back `stateReason: NOT_PLANNED`.

```bash
gh issue close <N> --repo <org>/<repo> --reason "not planned" \
  -c "<why closed not planned>"
```

## Verification read-back

```bash
gh issue view <N> --repo <org>/<repo> \
  --json number,title,labels,assignees,milestone,projectItems,issueType
```

## Board card check

The authoritative board check is the item list filtered to the issue number
(shows Status + custom Fields; `item-edit` to fix):

```bash
gh project item-list <board> --owner <owner> --format json
```

## Clone-free field writes

`gh issue create` prints the issue URL and has no `--json` flag — parse
the number from the URL. The type is set at creation with
`--type <TypeName>`; retyping an existing issue needs the GraphQL
write, `updateIssueIssueType(input:{issueId, issueTypeId})`, with `issueId` from
`gh api repos/<R>/issues/<N> --jq .node_id` and `issueTypeId` read from a
sibling issue of the DESIRED type — a same-repo sibling can carry any
type, so copying the first sibling's id sets that sibling's type, not
yours; read the type back with
`gh issue view <N> --repo <R> --json issueType` (outside a Git checkout,
pass `--repo` or the command cannot resolve the repository).
