# GitHub PR Ready Gate Commands

The GitHub mechanics behind the gate train in `SKILL.md`: read this when a
step routes you here — the body's load condition names
`references/github.md`; the commands and field names live only in this file.

## Pin the head (step 1)

Step 1 pins the head before any other gate runs: the PR's head commit and
draft state, read next to the local commit the validation ran against.
`headRefOid` must equal the local commit. `isDraft=false` already means
nothing to do: report and stop.

```bash
gh pr view <N> --repo <org>/<repo> --json headRefOid,isDraft,state
```

## CI green on that head (step 3)

Run before the flip; every check must be green. Every check `pass` or
`skip`. `fail` or `pending` means wait or fix; a red check is a gate doing
its job, never flipped past. Code-quality gates like SonarQube count as CI
here.

```bash
gh pr checks <N> --repo <org>/<repo>
```

## Triage complete (step 5)

Labels, assignee, milestone and the linked issue in one read.
`closingIssuesReferences` non-empty; an empty array means the issue link
was never created — run the Development-link procedure in
`sks-triage/references/pr-scope.md` before the flip.

```bash
gh pr view <N> --repo <org>/<repo> --json labels,assignees,milestone,\
closingIssuesReferences
```

## Parity and mergeability (step 6)

PR title equals the commit subject; `mergeable="MERGEABLE"`;
`CONFLICTING`/`DIRTY` means rebase onto `main` and restart at step 1.
`mergeable` is computed lazily — a fresh recompute is cheaper than a stale
`CONFLICTING`.

```bash
gh pr view <N> --repo <org>/<repo> --json title,mergeable,mergeStateStatus
```

## Flip (step 7)

This flips the draft to ready. Re-read `headRefOid` immediately before the
flip — it must still equal the validated commit, full ID against full ID.
After the flip, re-check: a changed head means `gh pr ready --undo` (back
to draft) and restart at step 1, never a success report.

```bash
gh pr view <N> --repo <org>/<repo> --json headRefOid -q .headRefOid
gh pr ready <N> --repo <org>/<repo>
gh pr view <N> --repo <org>/<repo> --json headRefOid,isDraft
```

GitHub rejects a review request aimed at the PR author (422) — the
approving review comes from the operator, not the agent.

## Read-back (Verification)

`isDraft=false`, `headRefOid` still the validated commit, `mergeable`
unchanged.

```bash
gh pr view <N> --repo <org>/<repo> --json isDraft,headRefOid,mergeable
```
