# CODEOWNERS-Gated Merges

## Merge procedure

A CODEOWNERS-gated merge needs an approval pinned to the exact head SHA.
Resolve the head, verify the approval, then merge:

```bash
# Resolve the current head SHA — the `view --json` copy lags
# force-pushes; trust this call.
gh api repos/<org>/<repo>/pulls/<n> --jq .head.sha
# Verify the approval's commit_id matches that SHA, then merge:
gh pr merge --squash --admin --match-head-commit <sha>
```

## After a force-push

After ANY force-push the old approval is void — say so and ask for a
re-approval instead of retrying the merge.
