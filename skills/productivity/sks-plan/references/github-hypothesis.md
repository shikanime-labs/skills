# GitHub Issue Type and Read-Back Commands

Read when opening the hypothesis issue on a repo whose issue types are
unknown, or when reading the issue and its verdict back; the loop, the
form, and its gates stay in `references/hypothesis.md`; the EXPERIMENT form
lives in `sks-issue`'s references.

## Check the issue types before creation

```bash
gh api repos/<org>/<repo>/issue-types
```

A repo without an `Experiment` type takes the type its date fields pin
to (`Feature`), never a null type.

## Read the issue and the verdict back

```bash
gh issue view <N> --repo <org>/<repo> --json title,labels,body
# body carries Hypothesis, Demands, Protocol sections; parent linked
gh issue view <N> --repo <org>/<repo> --json comments
# verdict comment present: confirmed or invalidated, evidence cited
```
