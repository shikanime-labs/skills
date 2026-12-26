---
name: sks-review
description: >-
  Use when reviewing code, a diff, a PR, or an issue — including unattended
  org-repo reviews: route by surface to the PR, issue, nixpkgs, NixOS-module, or
  catalog-skill topic.
version: 0.18.3
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-edit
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
      - sks-converge
      - sks-land
      - sks-pr
      - sks-harness
      - sks-edit
      - sks-autopilot
platforms:
  - linux
  - macos
  - windows
---

# Review

Route a review request to the matching topic and run the shared
core with it: the Flag test, severity labels, and finding format
below govern every surface. Reports only — never
auto-commit/merge/fix. Uses `git`, `gh`, and the harness
tools. Automation runs start in `sks-autopilot`, whose
auto-fix policy gates unattended review-to-fix runs and loads this skill; it
stays reports-only.

| Review surface | Topic |
| --- | --- |
| Pull request (core pass) | `references/pr.md` |
| Local diff, no PR | `references/pr.md` (local-diff items only) |
| Issue | `references/issue.md` |
| Upstream NixOS/nixpkgs PR | `references/nixpkgs.md` |
| NixOS-module repo PR (knix, machines, manifests class) | `references/nixos-modules.md` |
| Catalog or repo-local skill diff | `references/skills.md` |
| Dependency/lockfile bump PR — lock blob, vendor tree, Actions pin | `references/dependency-bumps.md` (routes to one file per ecosystem) |
| Container image tag/digest bump PR | `references/image-bumps.md` |
| UI diff touching rendered markup or components | `references/accessibility.md` |

If two rows match, load both topics and prefer the most specific
for the contested surface.

Read `references/conventions.md` when the repo under review uses the org's
standard stack (auth trust boundaries). Read `references/cloud-pi-native.md`
when reviewing a cloud-pi-native console PR (console architecture checkpoints,
French output templates, toolchain). The shikanime org stack is Keycloak /
NestJS / Prisma, which `references/conventions.md` covers.

Cross-strategy invariants:

- Reports only — never auto-commit, merge, or fix; a human approves.
- An empty change is refused, never reviewed: a PR or diff with no
  changes gets a warning and no review, verdict, or approval; an empty
  commit inside a real diff posts as a warning finding
  (`references/pr.md` step 1).
- Every file the pass read is marked viewed on the PR by the posting
  identity and read back as viewed before the pass closes
  (`references/pr.md` Posting).
- GitHub reviews post only on PRs (`references/pr.md`
  Posting); issue findings post as issue comments
  (`references/issue.md`); session-level findings stay in
  the chat.
- Findings qualify only under the `## Flag test` below (its
  criteria assume code findings); a surface topic applies its own
  criteria (`references/nixpkgs.md` builds and conventions,
  `references/skills.md` conformance ledger).

## Pipeline

The PR pass is a multi-pass pipeline, not one diff prompt: deterministic gate
and context bundle → parallel specialist subagents → critic noise filter →
walkthrough post. `references/pipeline.md` owns the recipe: small diffs run
every pass inline (the ~30k-char cap, `references/execution-pitfalls.md`), and
unattended reviews fan out whatever the size.

## When to Use

- "review this diff", "check before pushing", "review PR #N", "look at this PR"
  → `references/pr.md`
- "review this issue", "check this bug report" →
  `references/issue.md`
- "review this nixpkgs PR", "is this package update good to merge" →
  `references/nixpkgs.md`
- PRs in NixOS-module repos (knix, machines, manifests class) — the
  generic pass misses them; load `references/nixos-modules.md`
- PRs touching catalog skills (`skills/**`, `.agents/skills/**`) — the
  generic pass misses convention drift; load `references/skills.md`
- PRs dominated by a lockfile, vendored tree, or Actions pin — the generic pass
  reads the lock as prose; load `references/dependency-bumps.md`
- Container image tag/digest bumps — all the risk is in external claims; load
  `references/image-bumps.md`
- UI diffs touching rendered markup or components — the generic pass
  misses accessibility barriers; load `references/accessibility.md`
- Any org-repo PR review dispatched unattended (webhook) from automata
- After a task touching 2+ files
- Before opening/merging a PR

## Prerequisites

- Inside a git repo for local diffs; org-repo PR review clones a fresh
  scratch checkout instead
  (`references/unattended-pr-fetch.md`)
- `gh` authenticated for PR-level interaction
- Optional `ruff`/`eslint`/`tsc`/`go vet`/`pytest`, `ast-grep`,
  `semgrep` — skipped silently if absent

## Flag test

A `blocking` or `important` finding qualifies only when ALL hold: it
meaningfully affects correctness, security, performance, or maintainability;
it is discrete and actionable; it was introduced by the reviewed change
(never pre-existing or an intentional behavior change); a demonstrable call
path exists in the code — speculative generality fails this call-path test,
the YAGNI rung; the author would likely fix it. The test does not
gate `nit`, `suggestion`, `learning`, or `praise` — those stay reportable
under Severity Labels and never gate the verdict. It also does not gate
security-scan matches (pr.md step 3): any added-line match is `blocking`
regardless of call path. Confirm each qualifying finding against the tests
and call sites before posting, and keep traversing
the whole diff after the first one. Nothing qualifies at any tier → say
`No findings.` — never invent one to fill the report.

## Severity Labels

`blocking` / `important` / `nit` / `suggestion` / `learning` / `praise`.
Inline-anchoring syntax and the posting template:
`references/inline-comments.md`.

## Finding format

One line per finding: `<file>:L<line>: <severity>: <problem>. <fix>.`
Full format rules: `references/finding-format.md` — load before
posting findings.

## Pitfalls

- Empty diff → refuse per the invariant above; check `git status` to say
  why it is empty.
- Large diff (>15k chars) → split by file, review each.
- Delegated reviewer non-JSON → treat as FAIL (fail-closed).
- False positives → note intentional patterns, don't block.
- Lint/test tools absent → skip that check silently; verdict still runs.
- Always scope issue and PR queries to the explicit `org/repo`
  (`references/verify-pr-claims.md`). Report a failed or empty search; it
  never blocks the review.

## Toolchain

Verification and eval staging are documented procedures, not
shipped scripts: deterministic checks need no judgement,
assertions are judge-graded by design, and staged evals print
`EVAL PASS` and clean up scratch state. Follow
`sks-edit` `references/toolchain.md` by need (topic verification,
contrastive grading, staged fixture evals, cleanup).

## Verification

Done when the matched topic's own Verification section is
discharged: an empty change ended as a warning with no review posted;
the PR pass posts its head-pinned review and reads every reviewed file
back as viewed; the issue pass reads its comments back; and a surface
topic's ledger failures are posted as findings in that pass. A request
routed to a surface topic verifies per that topic.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-investigate` — root-cause research before any fix.
- `references/nixpkgs.md` — upstream NixOS/nixpkgs PR strategy.
- `references/nixos-modules.md` — NixOS-module repo checks.
- `references/skills.md` — catalog conformance ledger (pr.md step 1d).
- `references/accessibility.md` — WCAG audit for UI diffs.
- `sks-edit` `references/ts.md` — the TypeScript conventions these findings
  enforce.

## Cleanup

Resources a review leaves behind, and their removal.

### Scratch checkouts

Unattended org-repo reviews clone a fresh uniquely-named
scratch checkout (`references/unattended-pr-fetch.md`). Remove
the directory after posting (`rm -rf <scratch-dir>`); the
cloned head ref goes with it. Local reviews create no checkout.

### Review scratch files

Diff dumps and delegated-reviewer inputs live in `/tmp` or the
scratch dir. Remove the ones this review created once the
review is posted and read back. Posted comments and reviews
are records on the PR, never cleanup targets. A delegated
review that stalls or a subagent that loses its inputs:
`references/execution-pitfalls.md`.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
