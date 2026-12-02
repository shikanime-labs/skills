---
name: sks-review
description:
  "Use when reviewing code, a diff, or a PR: route the org-repo pass (YAGNI
  lens, security scan, issue cross-check) or the upstream NixOS/nixpkgs PR
  review strategy."
version: 0.7.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - code-review
      - yagni
      - conventions
      - security
      - github
      - pull-requests
      - nixpkgs
    related_skills:
      - sks-comment
      - sks-pr-resolve
      - sks-land
      - sks-pr
      - sks-edit
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Review

Route a review request to the matching strategy. Two review domains ship
here: the org-repo PR pass below — the YAGNI lens, the security scan,
the issue cross-check, and GitHub posting — and the upstream
NixOS/nixpkgs PR strategy (`references/nixpkgs.md`): build every changed
package with `nixpkgs-review`, then check the diff against nixpkgs
conventions. Reports only — never auto-commit/merge/fix. Uses `jj`, `gh`,
and standard Hermes tools.

Read `references/conventions.md` when the repo under review uses the org's
standard stack (auth trust boundaries). Read `references/cloud-pi-native.md`
when reviewing a cloud-pi-native console PR (console architecture
checkpoints, French output templates, toolchain). When operating in a
shikanime org, read `references/shikanime.md` for the org stack
mapping.

The mechanics below (added-line security scan, independent fail-closed reviewer)
follow the human-gated flow: the agent posts findings and a verdict, a human
approves.

## Strategy routing

| Request | Strategy |
| --- | --- |
| Local diff or org-repo PR — "review this diff", "review PR #N", check before push/merge | PR pass below, steps 1-6 |
| Upstream NixOS/nixpkgs PR — "review this nixpkgs PR", "is this package update good to merge" | `references/nixpkgs.md` |

Cross-strategy invariants:

- Reports only — never auto-commit, merge, or fix; a human approves.
- GitHub reviews post only on PRs (`## Posting (PRs)`); session-level
  findings stay in the chat.
- Findings qualify only under the `## Flag test` and carry severity labels on
  the PR pass (its criteria assume code findings); the nixpkgs strategy
  applies its own convention and build criteria (`references/nixpkgs.md`).

## When to Use

- "review this diff", "check before pushing", "review PR #N", "look at this PR"
- "review this nixpkgs PR", "is this package update good to merge" →
  `references/nixpkgs.md`
- After a task touching 2+ files
- Before opening/merging a PR

## Prerequisites

- Inside a jj repo (colocated or jj-native)
- `gh` authenticated for PR-level interaction
- Optional `ruff`/`eslint`/`tsc`/`go vet`/`pytest` — skipped silently if absent

## Procedure

**1 — Scope.** Diff + stat. Empty diff → tell user. >15k chars → split by file.
Command cheat-sheet: `references/commands.md`. Review the diff that would
merge, not the branch tip: `main@origin..@` locally; a PR's merge-base diff
against `main`.

**1b — Issue cross-check.** Before the verdict, search the repo's issues
and PRs related to the diff. Search by changed file paths, symbols, and the
subject keyphrase (`gh issue list -R <org>/<repo> --state all --search
"<symbol or path>" --limit 10`). Verify a recurring bug's fix against the
issue's root cause, not the symptom it names. Do not re-flag a tradeoff a
closed issue already accepted. Cite an open issue that covers the same
change. If the search finds nothing and the diff touches a
domain-specific area (infra, auth, storage), consult agent memory
for known pitfalls first. Never skip the search on the
assumption memory already covers the area.

**2 — High-level (Ponytail ladder).** Per change:

- (1) needed? speculative need → flag deletion, not review polish;
- (2) already in codebase? reuse before reviewing a re-implementation;
- (3) root cause not symptom — fix where all callers route through, not in the
  one path the ticket named;
- (4) test strategy present and owned by the right unit?

**2b — Decoherence check.** Per change, ask two questions
(distilled from [The Decoherence Trap](https://maevyn.codes/decoherence)):
does the diff touch a system with two or more coexisting paradigms for the
same concern (async styles, config layers, data-access paths), and does it
add a new way to do something the system already does? Either yes → the
finding is `important`: extend the dominant paradigm or finish the migration
in this change — a third way, or a deepened minority patch, raises the cost
of every later change even when it works locally. A compat shim inside the
blast radius is the same finding: remove it here, not "later". Not a review
blocker when the change IS the migration step — judge by whether the count
of coexisting paradigms goes down.

Apply the laziest-fix-that-works ladder. Deliberate corner-cuts found here
carry a `ponytail:` comment (ceiling + upgrade path).

**3 — Security scan (added lines).** Run `references/security-scan.md`. Any
match = `blocking`. Covers hard-coded secrets, shell/SQL injection,
`eval`/`exec`, unsafe deserialization, path traversal, XSS; plus auth
trust-boundary checks for the repo's stack (org-stack specifics:
`references/conventions.md`).

**4 — Independent verdict.** Self-review checklist + a delegated reviewer
agent (mapping: `sks-async/references/harness-delegation.md`) with only the
diff (no shared context, fail-closed on non-JSON):
`references/review-doctrine.md`. `passed` false on any security/logic finding.

**5 — Line-by-line.** Correctness (edge/error paths), maintainability
(naming/DRY/no premature abstraction), conventions.

**6 — Summary.** Severity-tag findings; post each inline at its line
(`references/inline-comments.md`), not one block; body = 2-3 sentence verdict +
praise. Standard doctrine: approve if it improves health even if imperfect;
request changes only on `blocking`. Never block on polish.

## Flag test

A `blocking` or `important` finding qualifies only when ALL hold: it
meaningfully affects correctness, security, performance, or maintainability;
it is discrete and actionable; it was introduced by the reviewed change
(never pre-existing or an intentional behavior change); a demonstrable call
path exists in the code; the author would likely fix it. The test does not
gate `nit`, `suggestion`, `learning`, or `praise` — those stay reportable
under Severity Labels and never gate the verdict. It also does not gate
security-scan matches (step 3): any added-line match is `blocking`
regardless of call path. Confirm each qualifying finding against the tests
and call sites before posting, and keep traversing
the whole diff after the first one. Nothing qualifies at any tier → say
`No findings.` — never invent one to fill the report.

## Severity Labels

`blocking` / `important` / `nit` / `suggestion` / `learning` / `praise`.
Inline-anchoring syntax and `gh api` template: `references/inline-comments.md`.

## Finding format

One line per finding: `<file>:L<line>: <severity>: <problem>. <fix>.` Keep the
exact line and exact symbol name in backticks, and a concrete fix, not
"consider refactoring". Drop restating what the line does, hedging ("perhaps"),
and throat-clearing. If the fix is not obvious from the problem, add the why.
Cite the full URL of a related issue when it confirms or contradicts the
finding. Full paragraphs only for security/architecture findings; resume the
one-line format after.

## Posting (PRs)

Review output — severity labels, inline anchoring at the diff line, one
review per head — is this skill's; the comment mechanics it posts
through (look-back before posting, directed-value bar, update of stale
comments) are `sks-comment`'s.

ONE review on the PR, inline comments per line
(`references/inline-comments.md`), not a block: each at its `path`/`line`,
severity-prefixed; body = 2-3 sentence verdict + one specific praise. Use a
top-level review comment (`gh pr review <N> --comment`) only when a finding has
no line anchor. No local-only summary — every finding lands on the PR. If
commits violate conventions, suggest a corrected plain-English message in the
body (author amends — reviewer never pushes).

When the PR author is a bot that will not act on review feedback
(Renovate, Dependabot, agent-generated PRs), review comments alone are a
dead end — hand the PR to `sks-land` when findings are non-blocking, or to
`sks-pr` / `sks-commit` when a fix is needed. The reviewer stays report-only;
a human approves.

## Pitfalls

- Empty diff → check `jj status`, tell user nothing to verify.
- Large diff (>15k chars) → split by file, review each.
- Delegated reviewer non-JSON → treat as FAIL (fail-closed).
- False positives → note intentional patterns, don't block.
- Lint/test tools absent → skip that check silently; verdict still runs.
- In jj workspaces `gh` can fail to resolve the repo; always pass `-R
  <org>/<repo>` to issue and PR queries. Report a failed or empty search;
  it never blocks the review.
- On flaky/long-latency providers, delegated reviewer fan-outs stall
  (2+ h, then connection errors) and may leave an empty PENDING review that
  blocks later posts (`gh api -X DELETE .../reviews/<id>` to clear). For
  diffs under ~30k chars, reviewing inline is faster and more reliable than
  delegating; verify posted inline comments via
  `pulls/<N>/comments?sort=created&direction=desc` (default page order hides
  recent comments on long threads).
- A reviewer subagent may find the diff file missing (tmp cleanup between
  steps): tell it to regenerate via `gh pr diff` if absent.

## Verification

Done when: all findings posted inline (severity-prefixed) in one review, body =
verdict + praise (2-3 sentences), corrected commit message suggested. Mapping:
any `blocking` → `REQUEST_CHANGES`; else `APPROVE` if confident, `COMMENT`
otherwise (`gh pr review <N> --request-changes|--approve|--comment`). A
request routed to the nixpkgs strategy verifies per `references/nixpkgs.md`.

## See also

- `sks-investigate` — root-cause research before any fix.
- `sks-edit-ts` SKILL.md — the TypeScript conventions these
findings enforce.
