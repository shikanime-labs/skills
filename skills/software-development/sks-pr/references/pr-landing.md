# PR Landing

Plain-`gh pr` landing notes for `sks-pr`. Read before merging or stacking a PR
this skill opened.

## Landing via plain `gh pr`

Stacks: where the `gh stack` extension is installed, use it to create, rebase,
and submit stacks of branches; land the TOP PR with
`gh stack merge <top-pr> --yes --squash` so GitHub waterfalls every parent
below in one action — on a merge-queue base the command enqueues the PRs
instead and the queue picks the merge method (see `sks-land`). Squash-merge
keeps a linear history and preserves parity between PR and commit
(title = commit subject, body = commit message). The extension is removed in
the shikanime org — `sks-harness` `references/shikanime.md`.

```bash
git rebase origin/main                 # ALWAYS rebase onto trunk before landing
gh pr merge <N> --repo <org>/<repo> --squash --match-head-commit <sha> \
  --body-file <file>                   # the merge body carries the required
                                       # trailer; never land with it empty
```

- The merge recipe is `sks-land`'s: its gates decide the strategy, the admin
  path, and whether a repo's ruleset vetoes every bypass. The one inline
  default, for self-approval-blocked repos (`sks-harness`
  `references/shikanime.md`): a verbal `lgtm` from the operator (the human who
  owns the approver account) authorizes an APPROVED review posted from the
  account that is NOT the PR author; read back `reviewDecision == APPROVED`,
  then merge pinned with `--squash --match-head-commit`. `--admin` never
  satisfies a code-owner review.
- **Conflict check** before merge:
  `gh pr view <N> --json mergeable,mergeStateStatus` (existing PR) or
  `git rebase origin/main` locally (conflict markers = author rebases; never
  push a conflict).
- For a lone branch use step 2c (`gh pr create`); landing still applies.
