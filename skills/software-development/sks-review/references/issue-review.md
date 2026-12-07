# Issue Review

Review an issue before anyone acts on it: read the claim, verify
it against the repo, cross-check related issues and PRs, and
comment qualifying findings on the issue. Issues take comments,
not verdicts — `references/pr-review.md` owns verdicts. Reports
only — never edit labels, bodies, or state without being asked.

## Scope

Read the issue body, its labels, and any linked PRs. Judge the
issue as written: what it claims, what evidence it cites, and
what change it asks for. A claim about the repo is unverified
until checked (below) — never restate it as fact in a comment.

## Issue cross-check

Before commenting on validity or novelty, search the repo's
issues and PRs by changed file paths, symbols, and the subject
keyphrase — search syntax and the older-gh fallback:
`references/issue-cross-check.md`. Verify a recurring bug's
reported root cause against the code, not the symptom the issue
names. Do not re-flag a tradeoff a closed issue already
accepted. Cite an open issue that covers the same change. If the
search finds nothing and the issue touches a domain-specific
area (infra, auth, storage), consult agent memory for known
pitfalls first. Never skip the search on the assumption memory
already covers the area.

## Verify claims

Every claim about the repo outside the issue text ("callers
migrated", "no stale references", "CI gates cover it") is
unverified until checked against the current tree.
`references/verify-pr-claims.md` carries the checks. A failing
CI check is attributed before it is treated as a code signal.

## Findings

A finding qualifies only under the Flag test in `SKILL.md` and
carries a severity label (`blocking` / `important` / `nit` /
`suggestion` / `learning` / `praise`) in the comment. On an
issue, `blocking` means acting on the issue as written would
ship the defect — the label never gates anyone by itself.

## Posting

Comment on the issue only when a finding qualifies; session-level
observations stay in the chat. Comment mechanics (look-back
before posting, directed-value bar, update of stale comments)
are `sks-comment`'s — this skill owns only what qualifies and
how it is labelled.

## Verification

Done when the cross-check search was discharged (results cited
or an empty result stated), every comment finding qualifies
under the Flag test, and each posted comment was read back on
the issue.
