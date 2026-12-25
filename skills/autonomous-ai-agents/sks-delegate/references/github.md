# GitHub PR Check Commands

Read when the pushed branch already backs a PR or the PR step has run —
the duplicate-stack check and the post-PR read live here; not needed at
default skill load. The body references both from Pitfalls and Verification.

## Push landed on an existing PR

`gh pr create` failing with "a pull request already exists" on your head
branch is not an error to work around: your push already stacked onto that
PR. Verify the PR's head equals your local HEAD, then document the delta in a
PR comment instead of opening a duplicate:

```bash
gh pr view <branch> --json headRefOid
```

## Verification after the PR step

```bash
gh pr view <N> --repo <org>/<repo> --json state,headRefName
```
