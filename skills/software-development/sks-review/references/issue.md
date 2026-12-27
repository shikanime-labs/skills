# Issue Review

Review an issue before anyone acts on it: read the claim, verify
it against the repo, cross-check related issues and PRs, and
comment qualifying findings on the issue. Issues take comments,
not verdicts — `references/pr.md` owns verdicts. Reports
only — never edit labels, bodies, or state without being asked.

## Scope

Read the issue body, its labels, and any linked PRs. Judge the
issue as written: what it claims, what evidence it cites, and
what change it asks for. A claim about the repo is unverified
until checked (below) — never restate it as fact in a comment.

## Completeness

Score the report against what a verifiable claim needs. Bug:
reproduction steps, expected versus actual behavior with the error
text, the version or commit it was seen on, and the environment.
Feature request: the problem statement, the proposed behavior, the
alternatives considered, and whether it conflicts with documented
project scope. Name each absent item and what it would settle — a
missing reproduction is the one gap that makes the claim
unverifiable, so it leads the report. The checklist judges the report
as written; it never substitutes for the cross-check, and a complete
report still gets verified against the repo.

## Issue cross-check

Before commenting on validity or novelty, search the repo's
issues and PRs by changed file paths, symbols, and the subject
keyphrase — search syntax and the older-gh fallback are in the
Issue Cross-Check section below. Verify a recurring bug's
reported root cause against the code, not the symptom the issue
names. Before calling a bug report valid, check it is not already
fixed at the reviewed revision: search target-bounded history and
merged PRs for the error text or symbol, and verify the fixing commit
is an ancestor of the reviewed head. A fix merged later, or present
on current main, is source-only evidence — never proof the
reporter's version shipped a fix; when the version is unknown, say
so. Do not re-flag a tradeoff a closed issue already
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

## Issue Cross-Check

Search syntax for step 1b of `references/pr.md`. Load when running the
issue cross-check.

Search by changed file paths, symbols, and the subject keyphrase
(`gh issue list -R <org>/<repo> --state all --search
"<symbol or path>" --limit 10` — current gh accepts `--state all`;
only if an older gh rejects it, fall back to `gh api
"search/issues?q=repo:<org>/<repo>+<terms>"` or run the list
twice, open then closed, and merge).
