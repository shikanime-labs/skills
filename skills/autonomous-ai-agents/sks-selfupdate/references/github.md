# GitHub Merge Verification Read

Read when the pass's PR has landed (step 4) or the Verification gate runs —
the merge read lives here; not needed at default skill load. The body
references it from step 4 and Verification.

## Read the merged PR

```bash
gh pr view <N> --json state,url
gh pr view <N> --json state   # reads MERGED once landed
```
