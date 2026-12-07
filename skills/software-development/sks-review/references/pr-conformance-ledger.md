# PR Conformance Ledger

The step 1e ledger of `SKILL.md`. Load before the verdict on every
PR review. `sks-pr` owns the conventions
(`references/pr-conventions.md` there); this file is the review
checklist over them.

A code-clean
diff on a non-conforming PR is not an approvable review — check the PR
itself against the conventions, not only the diff. Run the ledger owned
by `sks-pr` (`references/pr-conventions.md` there) live at the current
head: title parity with the head commit subject under the repo's own
class rules; body headings verbatim from the probed repo-then-org
template; base `main` or the declared stack parent; draft state; triage
completeness (labels, assignee, milestone, board card, reviewer — an
empty determinable field is a failure, not a detail to skip);
Development linkage read back through `closingIssuesReferences` with no
closing keyword or issue-link line in the body; and `mergeable`,
`mergeStateStatus`, `reviewDecision`, and unresolved-thread count
re-read from the live PR. This ledger is PR metadata and body shape,
distinct from the code conventions in step 5. Record each item
pass/fail; a determinable failure is posted as a finding under the
`## Flag test` and blocks `APPROVE` and thread resolution until the
author or triager fixes it or waives it on the PR — the reviewer
reports, never pushes the fix. Resolved threads never imply approval:
`reviewDecision` persists per head until the current head is
re-reviewed. For a local diff with no PR, apply only the items that
exist locally (commit subject, drafted body template) and mark the
rest not applicable. Reviewing a PR whose ledger was never run repeats
the defect at landing, where template, linkage, and triage fixes cost
an extra edit round on an already-reviewed head.
