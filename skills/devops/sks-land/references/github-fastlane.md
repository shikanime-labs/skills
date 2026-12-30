# GitHub Fastlane Merge Commands

The GitHub mechanics behind the eligibility gate and the merge in
`references/fastlane.md`: read this when a criterion or step routes you here —
the body's load condition names `references/github-fastlane.md`; the commands,
filters and field names live only in this file.

## Read the risk label (criterion 1)

Reads the `risk:*` label from the PR and its linked issues in one call;
the verdict is the highest-severity name found (the risk ladder itself is
in the body).

```bash
gh pr view <M> --repo <org>/<repo> \
  --json labels,closingIssuesReferences \
  --jq '[.labels[].name] +
        [.closingIssuesReferences[].labels[].name]'
```

## Count the diff (criterion 3)

```bash
gh pr view <M> --repo <org>/<repo> --json files \
  --jq '{files: (.files | length),
         lines: ([.files[].additions + .files[].deletions] | add)}'
```

## Screen the changed paths for trust boundaries (criterion 4)

A hit prints `DISQUALIFIED`.

```bash
gh pr view <M> --repo <org>/<repo> --json files \
  --jq '.files[].path' | grep -Ei 'lock|secret|\.enc\.|auth|iam|cert|token' \
  && echo DISQUALIFIED
```

## CI green on the current head (criterion 6)

```bash
gh pr checks <M> --repo <org>/<repo>
```

## Conventions parity (Procedure step 3)

`messageHeadline` arrives truncated (~70 chars + `…`) for long subjects;
a truncated headline that prefixes the title is parity, not a mismatch.

```bash
gh pr view <M> --repo <org>/<repo> --json commits,title \
  --jq '.commits[0].messageHeadline, .title'
```

## Merge pinned to the verified head (Procedure step 4)

`--admin` bypasses the branch protection on `main`;
`--match-head-commit` binds the merge to the exact head whose CI was
verified — a push landing between check and merge cannot hijack it.

```bash
R=<org>/<repo>; M=<PR>
HEAD=$(gh pr view "$M" -R "$R" --json headRefOid -q .headRefOid)
gh pr merge "$M" --repo "$R" --squash --admin --match-head-commit "$HEAD"
```

## Post the receipt (Procedure step 5)

The receipt names the risk level that justified the lane and the undo
path.

```bash
SQUASH=$(gh pr view "$M" --repo "$R" --json mergeCommit \
  --jq .mergeCommit.oid)
printf '%s\n' \
  "Fastlane: merged via the expedited path" \
  "(risk:<level> justified this lane; operator-designated trivial," \
  "CI green, eligibility passed)." \
  "To undo: \`git revert $SQUASH\`" \
  > /tmp/fastlane-note.md
gh pr comment "$M" --repo "$R" --body-file /tmp/fastlane-note.md
```

## Read-back (Verification and close-out)

`state == MERGED`; the last comment is the receipt, present and naming
the risk level.

```bash
gh pr view "$M" --repo "$R" --json state,mergeCommit   # MERGED
gh pr view "$M" --repo "$R" --json comments \
  --jq '.comments[-1].body'   # receipt present, names the risk level
```
