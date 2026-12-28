# GitHub PR Commands

Read when a `sks-pr` step names a GitHub read or write — the template
probes, the duplicate search, the create command, the merge-state and
signature reads, the Development link, the branch reads — and at the
verification read-back; not needed at default skill load. Org conventions
stay in `references/shikanime.md` and `references/cloud-pi-native.md`.

## Contents

- [Probe the PR template (step 2b)](#probe-the-pr-template-step-2b)
- [Search for a duplicate or a stack parent (step 2b)](#search-for-a-duplicate-or-a-stack-parent-step-2b)
- [Open the PR (step 2c)](#open-the-pr-step-2c)
- [Close a verification-only branch](#close-a-verification-only-branch)
- [Read the merge state (step 2d)](#read-the-merge-state-step-2d)
- [Read the commits, signature and remote head (step 2d)](#read-the-commits-signature-and-remote-head-step-2d)
- [Sweep a green run for warnings (step 2d)](#sweep-a-green-run-for-warnings-step-2d)
- [Link the issue in the Development sidebar (step 3b)](#link-the-issue-in-the-development-sidebar-step-3b)
- [Locate a user-pushed branch](#locate-a-user-pushed-branch)
- [File-valued writes](#file-valued-writes)
- [Verification read-back](#verification-read-back)

## Probe the PR template (step 2b)

Run BOTH probes before writing any body — the repo-local probe alone
misses an org-level template. When a template exists, reshape with
`gh pr edit --body-file` before reporting done.

```bash
ls .github/PULL_REQUEST_TEMPLATE* 2>/dev/null || echo "no repo template"
ORG=${REPO%/*}
gh api repos/$ORG/.github/contents/.github --jq '.[].name' 2>/dev/null \
  | grep -i pull_request_template || echo "no org template"
```

## Search for a duplicate or a stack parent (step 2b)

Open AND recently-closed (~30d) PRs by title keywords — a near-identical
open title or an identical recently-closed title+body is a halt. The open
list with head branches is what the stack decision reads.

```bash
gh pr list --repo "$ORG/<repo>" --state all \
  --search "<title keywords> updated:>=<30 days ago>" \
  --json number,title,state
gh pr list --repo "$ORG/<repo>" --state open --json number,title,headRefName \
  --jq '.[] | "\(.number)\t\(.title)\t\(.headRefName)"'
```

## Open the PR (step 2c)

Always pass `--head` explicitly: without it `gh pr create` can abort with
"you must first push the current branch" right after a successful push — on
a brand-new branch or a `--repo`-addressed repo gh cannot infer the head;
pass `--head <branch>` instead of re-pushing. `<org>:<branch>` is a fork
cross-reference: on a branch that already lives in the base repo GitHub
looks for a fork named `<org>` and fails with "No commits between … Head
ref must be a branch". Use the `<org>:` prefix only when the branch lives
in a fork. A stacked PR opens with `--base <their-branch>` instead of
`main`. Every PR opens as a draft: add `--draft` at creation.
`sks-harness` ships `scripts/push.py`, which runs this sequence for a git
worktree under the `gh` account that `--push-as` names.

```bash
ORG=<org>
git remote add origin "git@github.com:$ORG/<repo>.git" 2>/dev/null || true
git push -u origin <branch>
```

```bash
gh pr create --repo "$ORG/<repo>" --base main --head "$branch" \
  --title "TITLE" --body-file <body-file>   # body: queried template or
                                            # the fallback shape from
                                            # sks-edit; issue link =
                                            # Development metadata added
                                            # at triage, not a body line
```

In repos whose CI workflow skips draft PRs (the skills repo's
`Integration` workflow), check runs report `skipped` and `gh pr checks`
prints nothing — a parked draft can never satisfy the green gate.

## Close a verification-only branch

A PR whose only payload is a probe is closed the same turn, the reason as
its closing comment:

```bash
gh pr close --comment <reason> --delete-branch
```

## Read the merge state (step 2d)

GitHub's `mergeable` is computed lazily — a fresh `git rebase origin/main` +
re-push forces recompute. Don't declare done on stale `CONFLICTING`.

```bash
gh pr view <N> --repo "<org>/<repo>" --json mergeable,mergeStateStatus
# expect mergeable="MERGEABLE"; "CONFLICTING" = rebase didn't take,
# "BEHIND" = main advanced (rebase again)
```

`CONFLICTING`/`DIRTY` = real conflict; `BLOCKED` = pending CI, not
conflict.

## Read the commits, signature and remote head (step 2d)

After the push, the commit list must read EXACTLY the intended commit(s)
before `gh pr ready` — a foreign commit in the list means rebase the
branch, not merge-and-apologize. The signature must read `true`; the
remote head must equal the local branch head.

```bash
gh pr view <N> --json commits
gh api repos/<org>/<repo>/commits/<head-sha> --jq '.commit.verification.verified'
gh api repos/<org>/<repo>/git/ref/heads/<branch>
```

## Sweep a green run for warnings (step 2d)

A passing `test`/`check` step can emit a drift or deprecation warning the
pass/fail column hides. Sweep the run-scoped log:

```bash
gh run view <run-id> --repo "<org>/<repo>" --log | grep -iE 'warn|deprecat|drift'
```

The per-job endpoint (`gh api repos/<org>/<repo>/actions/jobs/<id>/logs`)
can answer an empty body while the run log reads fine — treat an empty
job-log pull as a failed read, never a clean sweep, and fall back to the
run-scoped command.

## Link the issue in the Development sidebar (step 3b)

`Refs #N` in the body is a textual cross-reference; the Development
sidebar is a separate GraphQL edge — `addCloseIssueReferences`, with the
issue node id resolved for THIS unit in the same call that writes
(`issue(number:N)`). The mutation takes an opaque `I_…` node id: one
carried over from a previous unit links the new PR to the old issue, and
nothing errors. The read-back is the PR's `closingIssuesReferences` — it
must print the intended issue and nothing else; remove a wrong edge with
`removeCloseIssueReferences`, the same shape. The issue's
`CONNECTED_EVENT` timeline is append-only history: after a wrong link is
removed it still lists the PR; that is a log, not the live edge.

`clientMutationId: null` is the success payload, not a no-op — the
link/unlink mutations return nothing else, and a `--jq
'.data…clientMutationId // .errors[0].message'` filter prints a blank
line on success and on silence alike. Read the raw response once when a
mutation prints nothing, then verify the edge — never retry the mutation
on a blank line. Recipe: `sks-triage` `references/pr-scope.md`.

## Locate a user-pushed branch

Fleet clones use a main-only fetch refspec, so `git fetch origin` never
shows feature branches. Locate the repo holding the branch per candidate
repo, then `git fetch origin <branch>` and work off `FETCH_HEAD`.

```bash
gh api repos/<org>/<repo>/branches --jq '.[].name' | grep <branch>
```

## File-valued writes

`gh api -f body=@file` posts the PATH, not the file. Only `-F/--field`
expands `@<path>`; `-f/--raw-field` takes the string literally, so the
call exits 0 and the comment or body lands as one line of filesystem path.
Every write whose value comes from a file uses `-F body=@<file>`
(`gh pr create --body-file`, `gh pr edit --body-file` and
`gh pr comment --body-file` are already safe). Read the posted body back
and compare its byte count to the source file before reporting the write —
an exit 0 and a returned comment id prove only that something was posted.

## Verification read-back

```bash
gh pr view <N> --repo <org>/<repo> \
  --json title,baseRefName,body,labels,assignees,milestone,projectItems,reviewRequests
```

Expect base `main` (or repo default), a plain-English/`doc:` title, a body
linking the correct issue, and `mergeable="MERGEABLE"` (step 2d).
