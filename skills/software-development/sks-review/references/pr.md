# PR Review

The core PR pass: scope the merge-base diff, cross-check related
issues, verify the PR body's claims, run the high-level,
coherence, and security checks below, and post one head-pinned
review. Surface topics run alongside this pass when the diff
matches their surface: `references/nixpkgs.md` (upstream
nixpkgs), `references/nixos-modules.md` (module repos),
`references/skills.md` (catalog skill diffs, step 1d),
`references/accessibility.md` (UI diffs with rendered markup). Reports
only — never auto-commit/merge/fix. Uses `git`, `gh`, and standard
Hermes tools.

Unattended org-repo PR review (webhook from automata): fetch per
`references/unattended-pr-fetch.md`, then apply
`references/re-review-head-movement.md` before posting.

A diff dominated by a lockfile, vendored tree, or Actions pin runs
`references/dependency-bumps.md` alongside this pass; a container image tag/
digest bump runs `references/image-bumps.md`. The passes below are the pipeline
of `references/pipeline.md` — its inline-vs-fan-out scaling rule governs every
pass.

## Procedure

**1 — Scope.** Diff + stat. Empty change → refuse: warn, post no review,
give no verdict; an empty commit inside a real diff posts as a warning
finding. Recipe: `references/commands.md`, empty-change gate.
>15k chars → split by file.
Command cheat-sheet: `references/commands.md`. Review the diff that would
merge, not the branch tip: `origin/main..HEAD` locally; a PR's merge-base diff
against `main`. Unattended PR fetch, big-PR fallbacks, and the
merge-base sanity check against `gh pr view --json additions,deletions`:
`references/unattended-pr-fetch.md`. PRs that split, merge, or relocate
many skill/config dirs: run the verify script in
`references/restructure-split-audit.md` before the verdict.

**1b — Issue cross-check.** Before the verdict, search the repo's issues
and PRs related to the diff. Search by changed file paths, symbols, and the
subject keyphrase — search syntax and the older-gh fallback:
`references/issue.md`. Verify a recurring bug's fix against the
issue's root cause, not the symptom it names. Do not re-flag a tradeoff a
closed issue already accepted. Cite an open issue that covers the same
change. Read the linked issue's comments, not only its body: the author's
own follow-up notes can name a correction the diff then skipped, and a
correction named there and absent from the diff is a finding. If the search
finds nothing and the diff touches a domain-specific area (infra, auth,
storage), consult agent memory
for known pitfalls first. Never skip the search on the
assumption memory already covers the area.

**1c — PR body claims.** Every body claim about the repo OUTSIDE the diff
("callers migrated", "no stale references", "CI gates cover it") is
unverified until checked against the base tree — an additive diff cannot
have deleted anything. A failing CI check is attributed before it is
treated as a code signal. `references/verify-pr-claims.md`.

**1d — Skills slice.** When the diff touches skills (`skills/**`,
`.agents/skills/**`, registration manifests), load
`references/skills.md` and run its conformance ledger before the
verdict. Its determinable failures post under the `## Flag test`
and block `APPROVE` until the author fixes it or waives it on the
PR; a diff touching no skill files skips this step.

**1e — PR convention ledger.** Before the verdict on a PR, run
the PR Conformance Ledger below live at the
current head. `sks-pr` owns the conventions; a determinable
failure posts under the `## Flag test` and blocks `APPROVE` until
the author or triager fixes it or waives it on the PR. For a
local diff with no PR, apply only the items that exist locally.

**1f — Deterministic gate and context bundle.** Run `references/pipeline.md`
pass 1 over the changed files; the bundle feeds step 4.

**2 — High-level (Ponytail ladder).** Per change:

- (1) needed? speculative need → flag deletion, not review polish;
- (2) already in codebase? reuse before reviewing a re-implementation;
- (2b) coherence gate: a diff adding a second model of what an owner
  (skill, module, doc) already models is sent back — extend the owner
  or reshape to disjoint scope; patchwork is the debt review exists to
  stop;
  Measurable checks, the pressure-cue rule, and the refusal
  record: `references/coherence-gate.md` — load when a (2b)
  candidate appears.
- (3) root cause not symptom — fix where all callers route through, not in the
  one path the ticket named;
- (4) test strategy present and owned by the right unit?

Apply the laziest-fix-that-works ladder. Deliberate corner-cuts found here
carry a `ponytail:` comment (ceiling + upgrade path).

**3 — Security scan (added lines).** Run `references/security-scan.md`. Any
match = `blocking`. Covers hard-coded secrets, shell/SQL injection,
`eval`/`exec`, unsafe deserialization, path traversal, XSS; plus auth
trust-boundary checks for the repo's stack (org-stack specifics:
`references/conventions.md`).

When the diff touches authentication, user input, file uploads,
secrets, payments, or adds an API endpoint, also run the semantic
checklist in `references/security-checklist.md` — the scan catches the
known shapes, the checklist catches the missing defenses.

**3b — NixOS-module repos.** For knix/machines/manifests-class PRs
load `references/nixos-modules.md` and run its checks alongside this
pass.

**4 — Parallel specialists.** Self-review checklist first,
`references/review.md`. Run `references/pipeline.md` pass 2: fan out the
specialist subagents on the step 1f bundle; under the
`references/execution-pitfalls.md` cap run the lenses inline, unattended
reviews fan out whatever the size. `passed` false on any security/logic
finding.

**5 — Line-by-line.** Correctness (edge/error paths), maintainability
(naming/DRY/no premature abstraction), conventions.

A diff that fixes a reported bug, or adds a field, branch, or path to
a shape that exists on more than one path (sandbox vs production, stub
vs real, feature-flag branches), must carry a regression test at the
failure shape — the pattern checklist and the bug-fix evidence bar are
in `references/regression-patterns.md`; load it on those diffs. On a
file with a measured low structural-health score, the minimal diff is
the bar: a drive-by refactor is a finding, not a virtue.

When new code matches an id from one subsystem against a
collection from another, verify the id's declared domain at
its SOURCE before trusting the match: `references/producer-domain.md`
— load when a cross-subsystem id match appears. Grep the
producer, not only the consumer.
Port/rewrite PRs (framework port, view rewrite, channel re-routing):
audit the deleted path's side-effects per
`references/port-rewrite-audit.md` before the verdict.
On deletion-heavy diffs run the deletion audit: check out the head sha, `git
clone --filter=blob:none --no-checkout`, `git fetch origin <head-sha>`, `git
checkout <head-sha>` — `--branch` rejects shas, and search the tree for every
deleted CSS class, i18n key, and exported symbol, excluding its defining file —
dead references pass tsc/lint/build and surface only as silent visual or copy
breakage. Confirm against the base sha, `gh api
repos/<org>/<repo>/contents/<file>?ref=<baseRefOid>`, before calling a reference
"still live": the base copy proves the PR itself broke it.

**5b — Critic filter.** Run `references/pipeline.md` pass 3 before the
summary: ground, dedupe, and calibrate every candidate finding.

**6 — Summary.** Severity-tag findings; post each inline at its line
(`references/inline-comments.md`), not one block; body = 2-3 sentence verdict +
praise. Standard doctrine: approve if it improves health even if imperfect;
request changes only on `blocking`. Never block on polish.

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

Posting mechanics — payload file and head pin, and the re-fire
rule: `references/posting.md` — load before posting a PR review.

Mark viewed: once the review is accepted, mark the files the pass read as
viewed under the identity that posted it, then read the state back over
the whole PR (`references/commands.md`). A file left `UNVIEWED` was not
reviewed — review it before closing the pass. A `DISMISSED` file changed
since the last pass: re-review it, never only re-mark it.

Verdict-choice rules (look-back corroboration, the
requested-review COMMENT case, bot-authored PRs):
`references/posting.md`.

Stale-review dismissal: when the head moved, a `CHANGES_REQUESTED`
review pinned to the superseded head should have been auto-dismissed
on push — if it survived (setting off or GitHub incident), dismiss it
per `references/re-review-head-movement.md` before posting the new
review.

## Pitfalls

- Flaky/long-latency providers stall delegated reviews: see
  `references/execution-pitfalls.md`.
- `gh pr diff` 406s `too_large` past 300 changed files while `gh pr view`
  still works: see `references/unattended-pr-fetch.md`.
- Git transport can die with `Could not resolve host: github.com` while
  the API is fine: see `references/unattended-pr-fetch.md`.
- The PR head can move mid-review (author amends/force-pushes): re-fetch
  and re-review per `references/re-review-head-movement.md`.

## Verification

Done when: an empty change ended as a warning with no review posted;
all findings posted inline (severity-prefixed) in one review
pinned to the current head, every reviewed file read back `VIEWED`
by the posting identity, the skills ledger (`references/skills.md`,
step 1d) discharged or its failures posted as findings in that
review, body = verdict + praise (2-3 sentences),
corrected commit message suggested, and the posted review read back
(`references/inline-comments.md`). Mapping:
any `blocking` → `REQUEST_CHANGES`; else `APPROVE` if confident, `COMMENT`
otherwise (`gh pr review <N> --request-changes|--approve|--comment`). A
request routed to a surface slice verifies per that slice.

## PR Conformance Ledger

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
re-read from the live PR, plus the head commit's signature state —
`required_signatures` on the base protection makes an unsigned head
unmergeable even once APPROVED (`gh api
repos/<org>/<repo>/commits/<head-sha> --jq .commit.verification`), so
report it as a gate note before the approval is spent. This ledger is PR
metadata and body shape, distinct from the code conventions in step 5.
Record each item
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
