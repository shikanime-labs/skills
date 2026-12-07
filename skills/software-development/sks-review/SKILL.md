---
name: sks-review
description:
  "Use when reviewing code, a diff, or a PR — including unattended
  org-repo reviews: route the org-repo pass (YAGNI lens, security scan,
  issue cross-check, NixOS-module checks) or the upstream NixOS/nixpkgs
  PR review strategy."
version: 0.8.0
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
      - sks-context
      - automata-unattended-exec
platforms:
  - linux
  - macos
  - windows
---

# Review

Route a review request to the matching strategy. Two review domains ship
here: the org-repo PR pass below — the YAGNI lens, the security scan,
the issue cross-check, the skills-conformance ledger, and GitHub posting —
and the upstream
NixOS/nixpkgs PR strategy (`references/nixpkgs.md`): build every changed
package with `nixpkgs-review`, then check the diff against nixpkgs
conventions. Reports only — never auto-commit/merge/fix. Uses `jj`, `gh`,
and standard Hermes tools.

Read `references/conventions.md` when the repo under review uses the org's
standard stack (auth trust boundaries). Read `references/cloud-pi-native.md`
when reviewing a cloud-pi-native console PR (console architecture
checkpoints, French output templates, toolchain). When operating in a
shikanime org, read `references/shikanime.md` for the org stack
mapping. An org-repo PR review dispatched unattended (webhook) from
automata follows `references/unattended-pr-fetch.md` for the diff and
`references/re-review-head-movement.md` before posting.

The mechanics below (added-line security scan, independent fail-closed reviewer)
follow the human-gated flow: the agent posts findings and a verdict, a human
approves.

## Strategy routing

- Local diff or org-repo PR — "review this diff", "review PR #N", or a
  check before push/merge → PR pass below, steps 1-6.
- Upstream NixOS/nixpkgs PR — "review this nixpkgs PR", "is this package
  update good to merge" → `references/nixpkgs.md`.

Cross-strategy invariants:

- Reports only — never auto-commit, merge, or fix; a human approves.
- GitHub reviews post only on PRs (`## Posting (PRs)`); session-level
  findings stay in the chat.
- Findings qualify only under the `## Flag test` and carry severity labels on
  the PR pass (its criteria assume code findings); the nixpkgs strategy
  applies its own convention and build criteria (`references/nixpkgs.md`).
- Unattended org-repo PR reviews (webhook from automata): fetch per
  `references/unattended-pr-fetch.md`, then apply
  `references/re-review-head-movement.md` before posting.

## When to Use

- "review this diff", "check before pushing", "review PR #N", "look at this PR"
- "review this nixpkgs PR", "is this package update good to merge" →
  `references/nixpkgs.md`
- Any org-repo PR review dispatched unattended (webhook) from automata
- PRs in NixOS-module repos (knix, machines, manifests class) — the
  generic pass misses them; run `references/nixos-modules.md`
- PRs touching catalog skills (`skills/**`, `.agents/skills/**`) — the
  generic pass misses convention drift; run step 1d
- After a task touching 2+ files
- Before opening/merging a PR

## Prerequisites

- Inside a jj repo (colocated or jj-native) for local diffs; org-repo PR
  review clones a fresh scratch checkout instead
  (`references/unattended-pr-fetch.md`)
- `gh` authenticated for PR-level interaction
- Optional `ruff`/`eslint`/`tsc`/`go vet`/`pytest` — skipped silently if absent

## Procedure

**1 — Scope.** Diff + stat. Empty diff → tell user. >15k chars → split by file.
Command cheat-sheet: `references/commands.md`. Review the diff that would
merge, not the branch tip: `main@origin..@` locally; a PR's merge-base diff
against `main`. Unattended PR fetch, big-PR fallbacks, and the
merge-base sanity check against `gh pr view --json additions,deletions`:
`references/unattended-pr-fetch.md`. PRs that split, merge, or relocate
many skill/config dirs: run the verify script in
`references/restructure-split-audit.md` before the verdict.

**1b — Issue cross-check.** Before the verdict, search the repo's issues
and PRs related to the diff. Search by changed file paths, symbols, and the
subject keyphrase (`gh issue list -R <org>/<repo> --state all --search
"<symbol or path>" --limit 10` — current gh accepts `--state all`; only
if an older gh rejects it, fall back to `gh api
"search/issues?q=repo:<org>/<repo>+<terms>"` or run the list twice, open
then closed, and merge). Verify a recurring bug's fix against the
issue's root cause, not the symptom it names. Do not re-flag a tradeoff a
closed issue already accepted. Cite an open issue that covers the same
change. If the search finds nothing and the diff touches a
domain-specific area (infra, auth, storage), consult agent memory
for known pitfalls first. Never skip the search on the
assumption memory already covers the area.

**1c — PR body claims.** Every body claim about the repo OUTSIDE the diff
("callers migrated", "no stale references", "CI gates cover it") is
unverified until checked against the base tree — an additive diff cannot
have deleted anything. A failing CI check is attributed before it is
treated as a code signal. `references/verify-pr-claims.md`.

**1d — Skills-conformance ledger.** When the diff touches skills —
`skills/<category>/<name>/SKILL.md`, that skill's `references/`,
`evals/`, or `.skillignore`, `.agents/skills/**` in an app repo, or
the registration manifests (`README.md` catalog table, `skills.json`,
`package.json`) — verify the touched skill against the catalog
conventions owned by `sks-edit-skill` (its `## Anatomy of a Catalog
Skill` and `## References Coherence` sections) and, for the
instruction text itself, every applicable `sks-edit-*` skill for
the touched surface (`sks-edit-text` pragmatic STE for
agent-facing prose, `sks-edit-github-text` for GitHub text, the
surface editor where the skill teaches that surface); this step
links to those owners, it does not restate them. Check, per
touched skill:

- Frontmatter parses with every required field (`name`,
  `description`, `version`, `author`, `license: Apache-2.0`,
  `platforms`, `metadata.hermes.tags`,
  `metadata.hermes.related_skills`); `name` equals the directory;
  `description` is imperative `Use when …`, at most 200 characters,
  quoted when it contains a colon; every `related_skills` entry
  resolves to a skill in this repo.
- Body order `## When to Use`, `## Procedure` (numbered steps, each
  with a checkable completion criterion), `## Pitfalls`
  (`## Gotchas` is never used), `## Verification`, `## See also`;
  H1 is a Title Case noun phrase of at most three words, no
  punctuation, no em dash, no repeat of the slug.
- Instruction text: procedural sentences are imperative, at most
  20 words, one instruction per sentence; the condition comes
  before the command, in active voice; one word per concept, no
  synonym rotation; no semicolons, contractions, or parentheses
  in authored prose; one default per decision, alternatives named
  as escape hatches with their scope condition; negations are
  preserved, never dropped to compress a sentence. Judge only
  text the diff introduces or changes.
- Progressive disclosure and graph linking: detail past ~5,000
  tokens lives in `references/<topic>.md` with an explicit load
  condition; a fact stated in a reference is not restated in
  `SKILL.md`; a process another skill owns is referenced by name,
  never re-taught inline.
- References: Title Case H1 plus one intro paragraph (`##` sections
  when the file carries multiple topics); topic-based kebab-case
  filenames, never host or fleet names; no dated operational state;
  one recipe, one owner file — the others carry a one-line pointer.
- Evals and registration: a new skill carries `evals/evals.json`
  (`skill_name`; each entry `id`, `prompt`, `expected_output`,
  `files`, 3-5 objective assertions) and a `.skillignore` containing
  `evals/`; a touched skill's assertions are refreshed in the same
  change and pass; a new or renamed skill appears in all three
  registration surfaces (`README.md` table, `skills.json`,
  `package.json`).
- Markdown gate: `rumdl` clean on every touched file, references
  included (MD013 wrap at 80 columns, MD032 blank line before a
  list).

Record each item pass/fail. A determinable failure is posted as a
finding under the `## Flag test` and blocks `APPROVE` until the
author fixes it or waives it on the PR — the reviewer reports, never
pushes the fix. A diff touching no skill files marks this step not
applicable; do not run the ledger on non-skill reviews.

**2 — High-level (Ponytail ladder).** Per change:

- (1) needed? speculative need → flag deletion, not review polish;
- (2) already in codebase? reuse before reviewing a re-implementation;
- (2b) coherence gate: a diff adding a second model of what an owner
  (skill, module, doc) already models is sent back — extend the owner
  or reshape to disjoint scope; patchwork is the debt review exists to
  stop;
  Measurable checks on this rung: count the models touched — a diff
  that raises the translation surface (a new paradigm beside an owned
  one, a second config format, a second helper doing a first helper's
  job) is REQUEST_CHANGES even when the author is human; pressure
  cues ("urgent", "ship today") never downgrade a 2b finding —
  urgency is the decoherence driver the doctrine names (`sks-context`);
  a rejected 2b leaves the refusal in the review thread as the record.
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

**3b — NixOS-module repos.** For knix/machines/manifests-class PRs run
`references/nixos-modules.md`: path literals resolve relative to the
FILE's own directory — prove them by realizing (`builtins.path`), never
by eyeballing; "eval-verified with a stub module" claims do not cover
path literals; `nix flake check` never instantiates `nixosModule`; audit
sops recipients host by host against the machines checkout.

**4 — Independent verdict.** Self-review checklist + a delegated reviewer
agent (mapping: `sks-async/references/harness-delegation.md`) with only the
diff (no shared context, fail-closed on non-JSON):
`references/review-doctrine.md`. `passed` false on any security/logic finding.

**5 — Line-by-line.** Correctness (edge/error paths), maintainability
(naming/DRY/no premature abstraction), conventions. When new code matches
an id from one subsystem against a collection from another, verify the
id's declared domain at its SOURCE (proto field comment, event variant's
type, defining const block) before trusting the match: `winner`-style
fields are often a faction/class id and the searched collection is often
filtered (alive-only, cached subset), so the lookup succeeds only by
numeric coincidence. Grep the producer for how the value is set, not
just the consumer that reads it, and prefer the producer's canonical
predicate (e.g. an `is_player_*` helper) over a hand-rolled lookup.
Port/rewrite PRs (framework port, view rewrite, channel re-routing):
audit the deleted path's side-effects per
`references/port-rewrite-audit.md` before the verdict.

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

The full review payload (`event`, `body`, `comments[]`) goes through
`gh api --input` on a file written with the file-write tool — `-f`/`-F`
stringify arrays and the API 422s `"..." is not an array`. Pin
`commit_id` to the head sha re-fetched immediately before posting
(`gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha`); a review pinned
to a superseded head lands on the old-commit view and reads as
unreviewed on the current files. Verify each inline anchor before
posting (`references/inline-comments.md`).

Before posting anything on a re-fired review request, compare the current
head sha against the head your last review covered — same head is NOT a
new review: re-verify the prior findings against the live branch, report
status in chat, post nothing
(`references/re-review-head-movement.md`).

Look back before posting: bot reviews (CodeRabbit) often already flag the
same bug — cite their agreement as corroboration in your own finding,
never skip the finding because a bot made it.

When the commit author is the same human who asked for the review (the
agent identity only opened the PR), post the verdict as `COMMENT` with
the verified-gates summary instead of `APPROVE` — the comment is the
audit record and CODEOWNERS still owes the core approval; an approve
from the opening account is noise, not signal.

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
  `pulls/<N>/comments?per_page=100` filtered on the returned review id
  (default page order hides recent comments on long threads).
- A reviewer subagent may find the diff file missing (tmp cleanup between
  steps): tell it to regenerate via `gh pr diff` if absent.
- `gh pr diff` 406s `too_large` past 300 changed files while `gh pr view`
  works fine — get big-PR diffs from git
  (`references/unattended-pr-fetch.md`).
- Git transport can die with `Could not resolve host: github.com` while
  `gh api` still routes (blocky DNS): retry, or route through the DoH
  proxy (`references/unattended-pr-fetch.md`).
- The PR head can move mid-review (author amends/force-pushes): re-fetch
  the head sha and re-verify every finding at the new head before
  posting (`references/re-review-head-movement.md`).

## Verification

Done when: all findings posted inline (severity-prefixed) in one review
pinned to the current head, the skills-conformance ledger (step 1d)
discharged or its failures posted as findings in that review, body =
verdict + praise (2-3 sentences),
corrected commit message suggested, and the posted review read back
(`references/inline-comments.md`). Mapping:
any `blocking` → `REQUEST_CHANGES`; else `APPROVE` if confident, `COMMENT`
otherwise (`gh pr review <N> --request-changes|--approve|--comment`). A
request routed to the nixpkgs strategy verifies per `references/nixpkgs.md`.

## See also

- `sks-investigate` — root-cause research before any fix.
- `sks-edit-skill` SKILL.md — the catalog conventions step 1d verifies
  conformance to.
- `sks-edit-ts` SKILL.md — the TypeScript conventions these findings
  enforce.
- `automata-unattended-exec` — scratch-script rules for unattended runs.
