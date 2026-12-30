# GitHub Issue Thread Commands

Read when loading the issue, posting a resolution comment, moving durable
References into the body, or reading the thread back; the loop, its four
question kinds, and its gates stay in `references/refine.md`.

## Load the issue

```bash
gh issue view <N>
```

Read body + comments; the fog enumeration reads both.

## Post one resolution, move durable References

Each resolution is a single `gh issue comment` stating the decision
reached, nothing more. Findings stay in comments; only durable References
move into the body, via `gh issue edit`.

## Read the thread back

```bash
gh issue view <N> --repo <org>/<repo> --json number,title,comments
```

Every open question has a resolution comment; the body holds a problem
statement + References only.
