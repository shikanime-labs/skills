# GitHub Promotion Read

Read when a promoted trial has gone through `sks-dev` and its PR exists —
the promotion-path read lives here; not needed at default skill load. The
body references it from Verification.

## Read the promoted change's PR

```bash
gh pr view <N> --repo <org>/<repo> --json state,headRefName
```
