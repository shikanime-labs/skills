# GitHub Mechanics

The concrete `gh` and jj-to-origin recipes behind `SKILL.md`'s procedure:
the PR-template probe, the duplicate and stack search, the push-and-open
sequence, and the post-submit read-backs. Read when executing one of those
steps, not before.

## PR-template probe

Run both probes before writing any body; the repo-local probe alone misses
an org-level template:

```bash
ls .github/PULL_REQUEST_TEMPLATE* 2>/dev/null || echo "no repo template"
ORG=${REPO%/*}
gh api repos/$ORG/.github/contents/.github --jq '.[].name' 2>/dev/null \
  | grep -i pull_request_template || echo "no org template"
```

An org template found this way wins verbatim; reshape an existing PR with
`gh pr edit --body-file`.

## Duplicate / stack search

Search open AND recently-closed PRs by title similarity; halt on a
duplicate title instead of opening a second PR:

```bash
gh pr list --repo "$ORG/<repo>" --state all \
  --search "<title keywords> updated:>=<30 days ago>" \
  --json number,title,state
gh pr list --repo "$ORG/<repo>" --state open --json number,title,headRefName \
  --jq '.[] | "\(.number)\t\(.title)\t\(.headRefName)"'
```

`ORG` comes from the template probe above.

## Push and open the draft PR

```bash
ORG=<org>
jj git remote add origin "git@github.com:$ORG/<repo>.git" 2>/dev/null || true
jj bookmark track <branch> --remote=origin
jj git push --remote origin
gh pr create --repo "$ORG/<repo>" --base main --head "$branch" \
  --title "TITLE" --body-file <body-file>   # body: queried template or
                                            # the fallback shape from
                                            # sks-edit; issue link =
                                            # Development metadata added
                                            # at triage, not a body line
```

Always pass `--head` explicitly: without it `gh pr create` can abort with
"you must first push the current branch" right after a successful push.
`sks-harness` ships `scripts/push.py`, which runs this sequence for a jj
workspace under the `gh` account that `--push-as` names.

## Merge-state read-backs

After submit, before `gh pr ready`:

```bash
gh pr view <N> --repo "<org>/<repo>" --json mergeable,mergeStateStatus
# expect mergeable="MERGEABLE"; "CONFLICTING" = rebase didn't take,
# "BEHIND" = main advanced (rebase again)

# the commit list must hold EXACTLY the intended commit(s)
gh pr view <N> --json commits

# signature read through the API, not locally; must print true
gh api repos/<org>/<repo>/commits/<head-sha> \
  --jq '.commit.verification.verified'

# the remote head must equal the local bookmark head
gh api repos/<org>/<repo>/git/ref/heads/<branch> --jq '.object.sha'
```

Final verification read-back — confirm base, title, body issue link, and
the full triage classes:

```bash
gh pr view <N> --repo <org>/<repo> \
  --json title,baseRefName,body,labels,assignees,milestone,projectItems,reviewRequests
```

GitHub's `mergeable` is computed lazily — a fresh `jj rebase -d main` plus
re-push forces recompute; never declare done on stale `CONFLICTING`.
