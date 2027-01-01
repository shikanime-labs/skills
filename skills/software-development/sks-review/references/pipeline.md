# Multi-Pass Review Pipeline

Four passes reproduce a layered review pipeline instead of one diff prompt:
deterministic gate and context, the specialist lenses, a critic noise
filter, then the walkthrough post. The passes are steps, not rituals: a small
diff runs every pass inline in one head — delegating under ~30k chars is slower
and less reliable, `references/execution-pitfalls.md`. Fan out only when the
diff exceeds one head's reliable span, and never in an unattended run: its
children wait for the same model, and the run ends before they do.

## Pass 1 — Deterministic gate and context bundle

Collect the evidence before any LLM judgement:

1. Metadata, comments, and the merge-base diff, `references/pr.md` step 1,
   `references/unattended-pr-fetch.md`.
2. Read the CI results. Only for a check CI does not run, run the repo's own
   linters, type-checkers, and tests on the changed files, plus
   `semgrep --config=auto` when installed,
   `ruff`/`eslint`/`tsc`/`go vet`/`pytest` class. Record exact tool
   errors; absent tools skip silently and the verdict still runs.
   When the repo has a structural-health or maintainability analyzer,
   run it on the changed files and record the baseline; re-run after
   the change and treat a regressed score as a blocking finding —
   "tests pass" is not done on a file whose structural health dropped.
   An unavailable analyzer is reported as skipped, never a score
   invented.
3. Cross-file context: for every changed function, class, or signature, trace
   callers, definitions, and related tests across the whole repo — `ast-grep`,
   `sg`, when installed, ripgrep otherwise. The diff is not the blast radius; a
   signature change bites its callers, not its own hunk.
4. Body claims and issue cross-check, `references/pr.md` steps 1b/1c.

The bundle — the diff plus scan results: static-tool output and the caller/test
map — is the shared input for every pass-2 specialist, the dispatch input
`references/review.md` defines.

## Pass 2 — Specialist lenses

Work through the four lenses inline. Above the ~30k-char cap, an attended run
splits the files between at most two children via `delegate_task`; harness mapping:
`sks-task/references/fan-out.md`. Each child applies all four lenses to its
files, stops at 25 tool calls, and never delegates. Each
child receives the full bundle inline in its own context — a child knows
nothing about this session — and
returns the fail-closed JSON contract of `references/review.md`, unparseable =
FAIL:

- **Correctness & edge cases:** logic flaws, race conditions, null/boundary
  errors, and callers the change broke — work the caller map, not only the diff.
- **Security:** `references/security-scan.md` patterns plus the stack's trust
  boundaries; any added-line match is `blocking`.
- **Performance & efficiency:** hot paths, N+1 access, unbounded reads, blocking
  calls on async paths.
- **Tests & testability:** changed behavior covered, tests owned by the right
  unit, no verification-only filler. A bug-fix diff without a regression
  test at the real failure shape is a finding
  (`references/regression-patterns.md`); a "covered" claim needs
  evidence — assertions verify behavior, not just a call or a 200, and
  the command exits 0 in the standard runner. A diff that weakens or
  deletes tests to go green is blocking.

## Pass 3 — Critic / noise filter

The reviewing head takes the union of the findings itself, never a subagent,
and grounds each one before it may post:

- the line number is real at the head sha — fetch the file and confirm the cited
  text sits there;
- the finding passes the `## Flag test` of `SKILL.md`, introduced by this
  change, demonstrable call path, author would fix it;
- severity is calibrated: `blocking` only when correctness, security,
  performance, or maintainability meaningfully moves;
- duplicates across specialists collapse to one anchor;
- anything a linter or CI already catches is dropped, not downgraded.

A finding the critic cannot ground is dropped, never softened into a nit to keep
it alive.

## Pass 4 — Walkthrough and post

`references/pr.md` Posting: one head-pinned review, each surviving finding
inline at its line, body = verdict + praise, `references/posting.md`,
`references/inline-comments.md`.

## Living memory

Before pass 1, consult agent memory and any project-local skill for the repo's
conventions and known intentional patterns, so established idioms are not re-
flagged. After posting, when a review establishes a repo-wide convention or
retires a false-positive class, record it in the repo's project-local skill or
persistent memory — the next pass starts from the learned rule, not a cold read.
