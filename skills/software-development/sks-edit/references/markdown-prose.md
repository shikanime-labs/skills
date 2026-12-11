# Markdown prose rules

Rules for markdown prose in skills, docs, commit/PR bodies. Mechanical
routing lives in SKILL.md; this file carries the content rules that need
examples.

## Line discipline

- Hard-wrap prose at 80 columns; one paragraph = a run of wrapped physical
  lines, never one 400-char line.
- Keep list items, table cells, and frontmatter values inside the same cap.
- After any scripted file rewrite, re-run the formatter over the touched
  files — a Python `write_text()` skips the linter CI runs, and a fix PR
  that ships an 86-char line invites a review round for the wrapper, not
  the change.
- When a scripted edit splices prose, print the edited lines and their
  lengths before committing: a length probe catches the wrap misses that
  a content probe cannot.

## Parentheses

No parentheses in authored prose; the base rule lives in
`references/text.md`. Convert the aside to one of, in preference order:

1. Its own sentence before or after the statement: "`manifests` enforces
   gitlint CC1 plus a required body; full URLs go in `Related:`."
2. An appositive between em dashes: "the daily pass across the org's
   repos — which orgs live in `references/shikanime.md` — runs once."
3. `per <skill>` / `via <tool>` for cross-references: "reconciled per
   `sks-converge`", "read via `gh pr checks`".
4. `such as` / `for example` for enumerations: "repos such as manifests
   and skills".

Parentheses stay legal inside code spans and fenced blocks, and inside
quoted text quoted verbatim (a CLI error string such as "accepts at most
1 arg(s)").

When a scripted pass rewrites parens in bulk, keep the legal classes as
explicit exclusions in the scan (strip fenced blocks and code spans first,
keep quoted-error lines), or the pass erodes verbatim quotes into
paraphrase.

## Cross-reference shorthand

When a rule routes to a sibling skill, reference, or command, name the
skill directly with `per <skill>` or `see <reference>` instead of
parenthesizing the name after a prose verb.
