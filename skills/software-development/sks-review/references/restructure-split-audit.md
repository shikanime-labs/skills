# Large restructure/split PR audits

For PRs that split, merge, or relocate many skill/config dirs, lint and
markdown checks do NOT catch the regressions that actually happen. Run
one scratch verify script over the checked-out head that asserts, in
order:

1. Every manifest entry's `path` resolves to a real `SKILL.md`.
2. Frontmatter `name` equals the directory basename.
3. Every on-disk skill appears in the manifests and vice versa.
4. No `related_skills` entry names a nonexistent skill.
5. Every `evals.json` parses.

Then grep the tree for encoding regressions that pass every linter: CRLF
files (`grep -rlP '\r$'`) and double-encoded UTF-8 mojibake
(`grep -rlP 'â€'` — an em-dash that round-tripped through a Windows
clipboard becomes `â€”`). Report per-file counts, not spot checks. Also
grep for broken inline-code openers (`grep -rn '\w``[a-z]'`) — a
double-backtick opener with single closer renders mangled and no tool
flags it.

## Stale identifiers hide in DATA files, not just prose

When a PR renames or splits skills, assertions in `evals.json` and
manifests that hardcode the OLD name survive the copy and can never pass
(e.g. split surface evals still asserting the monolith's frontmatter
name). Grep the tree for every old-name identifier and diff each hit
against the skill/dir it now lives in. Grep the BARE identifier, never
the quoted phrase: JSON frequently escapes apostrophes as `\u0027`, so a
grep for `'name' equals` silently misses every hit — decode with a python
scratch script or match `\u0027<id>\u0027`.

## Validate the PR's new eval assertions mechanically

For each `evals.json` the diff touches, parse it at the head and check
every quoted substring inside an assertion against the paired `SKILL.md`
at the same ref — an assertion quoting text the body does not carry can
never pass and silently zeroes the suite's coverage. Script it in one
pass and report per-assertion PASS/FAIL; per-suite eyeballing misses the
one dead quote.

## Prose-lint gates: ADDED lines only

MD013 line-length, mojibake, and CRLF violations that pre-exist on `main`
fail the flag test — count them from
`git diff -U0 <merge-base>..<head> -- '*.md' | grep '^+'`, never from
whole files, or a clean PR drowns in the repo's existing lint debt.

## Rename triage

`git diff --name-status -M <mb> <head>` — R100 rows are pure moves (skip
content review), everything below R100 plus A/D/M rows gets a full read.
Before flagging a missing referenced file, check whether the pointer
already dangled at the merge-base (`git show <mb>:<path>`): pre-existing
dangling refs and intentional cross-skill pointers (`sibling-skill
references/x.md` prose pointing at another skill's dir) are not introduced
by the PR and fail the flag test.
