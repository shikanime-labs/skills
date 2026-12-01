---
name: sks-commit
description:
  "Use when committing in a target-org repo: plain-English imperative titles
  and repo-enforced hooks (gitlint, DCO) win."
version: 0.5.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - jj
      - commit
    related_skills:
      - sks-review
      - sks-dev
      - sks-pr
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Commit

Commit in the target org's repos. Repo-enforced hooks
(gitlint, commitlint, DCO) ALWAYS win over the defaults below — detect them per
repo, never assume.

## When to Use

- Any commit in a target-org repo. For shikanime-org conventions (the remote
  split between local path and gh remote, protected-main repos), read
  `references/shikanime.md` when operating in a shikanime org. For
  cloud-pi-native commitlint rules (French org, conventional English commits
  with `body-leading-blank`), read `references/cloud-pi-native.md` when
  committing in that org.

## Prerequisites

- Working tree in target repo; `gh` authenticated.
- Branches push to `origin` (the cloned org repo). Where the local path and
  the gh remote disagree, trust the gh remote (the org remote split — see
  `references/shikanime.md`).
- jj repos: `jj bookmark track <branch> --remote=origin` before any push.

## Commit style (when no hook enforces otherwise)

Prose mechanics for the message (free-text body, full URLs in `Related:`,
one clean trailer block, no formatter runs) are owned by
`sks-edit-github-text` SKILL.md. This skill owns the commit-specific
shape:

- **Subject casing**: sentence case — first word capitalized, the rest lowercase
  except proper nouns and skill names spelled as in the catalog
  (`sks-moderate`, never `SKS-Moderate`). No Title Case, no ALL-CAPS.
- **Code repos**: plain English, imperative, capitalized title, **no prefix**.
  The body explains the atomic change: what it does and why, in the commit
  message — never in code comments. Zero comments by default: extract a
  subfunction or named intermediate instead; a comment passes only the
  unreachable-fact bar (workaround trick, algorithm source, external
  service error quirk, non-obvious invariant) in
  `skills/software-development/sks-edit-text/references/comment-policy.md`. Two
  trailers ALWAYS, by default, in this order:
  `Hermes-Session: $(hostname):$HERMES_SESSION_ID`, then
  `Co-authored-by: Automata <automata@shikanime.studio>`. The session
  trailer maps a landed commit back to the conversation that authored it;
  the hostname qualifies the key because a session id is unique only
  inside one instance. GitHub collapses the trailer under the message and
  indexes it in commit search. Never hand-write the id, read it from the
  environment. One logical fix per
  commit. Subject ≤ 72 chars — GitHub's `messageHeadline` truncates the first
  line at 72 bytes with `…`, breaking title-parity checks downstream.
  - Good: `Force NFS v4.0 on RWX StorageClasses` + trailer.
  - Bad: `fix: force nfs v4.0` (conventional prefix not used here).
- **Doc repos**: `doc:` prefix, else same shape. No `(...)` in titles/labels.

## Squash / multi-commit hygiene

`jj squash` / `gh pr merge --squash` emit INTERNAL artifacts — strip before
commit/merge:

- `*` bullet lines separating former descriptions.
- `---------` separators where descriptions overlapped. Final message = exactly
  one plain-English subject + the correct trailers:
- Exactly ONE Automata co-author trailer
  (`Co-authored-by: Automata <automata@shikanime.studio>`), always — this is
  the default, not conditional on the org, and exactly ONE
  `Hermes-Session:` trailer beside it. Both appends are idempotent: add a
  trailer only when the assembled message does not already carry it — an
  append onto a body that includes it lands two (PR #536). Never a self
  `Co-authored-by:` or repeated `Signed-off-by:`.
- `Signed-off-by: <user>` only where a hook/ruleset requires DCO.
- Never rely on GitHub's auto-concatenation of branch commits — pass it clean:

```bash
gh pr merge <M> --repo <org>/<repo> --squash \
  -t "<plain-English subject> (#<PR number>)" \
  --body-file <file>   # coherent body; no * bullets, no ----- separators;
                        # exactly one Automata co-author trailer — append
                        # only if the body does not already carry it
```

`-m` is the `--merge` strategy boolean, not a message flag —
`gh pr merge -m "subject" -m "body"` fails with "accepts at most 1 arg(s)".

## Repo-enforced overrides

```bash
ls .gitlint .commitlintrc* commitlint.config.* 2>/dev/null
grep -rl "Signed-off-by" .github/ 2>/dev/null
```

- A gitlint-enforced repo enforces a **body** (B6 "body message is missing")
  and a `Signed-off-by` (CC1). A commit with both + no `Related:` passes. See
  `references/example-commit.md` for a filled example.
- PR↔commit parity: the PR title equals the commit subject and the PR body
  restates the commit message — the landed squash subject appends the
  `(#<PR number>)` suffix (below), which parity excludes — unless the repo's
  own conventions (PR template, semantic-PR-title checks, commitlint rules)
  say otherwise, which then wins (see `sks-pr`).
- Any repo with `commitlint`: follow its config.

## Procedure

1. Stage only the intended files.
2. Commit; three `-m` blocks = subject + body + trailer paragraph:

```bash
jj describe -m "<subject>" \
  -m "<body: what the atomic change does and why>" \
  -m "Hermes-Session: $(hostname):$HERMES_SESSION_ID
Co-authored-by: Automata <automata@shikanime.studio>"
```

3. Confirm the hook accepted it: `jj log -1`.

## Push / landing

See `sks-dev` for the push-to-origin and landing path. This skill owns the
commit only.

## Pitfalls

- Ignoring a repo hook → local commit rejected; detect first.
- Pushing a branch to the wrong remote — `origin` is the single push target.
- Forgetting `jj bookmark track <branch> --remote=origin` → push fails.
- Trailing period / lowercase start in subject — imperative, capitalized.
- Leaving jj `*` / `---------` artifacts or a self `Co-authored-by:` in a
  squashed message.

## Verification

```bash
jj log -1 --no-graph -T 'description' && jj status
test "$(jj log -r @- --no-graph -T 'description.first_line().len()')" -le 72
```

## See also

- `sks-edit-github-text` SKILL.md — prose mechanics this skill delegates.
- `sks-pr` — PR title/body derived from this commit (source of truth).
- `sks-dev` — branch discipline this feeds into.
- cloud-pi-native commitlint rules (English conventional commits,
  `body-leading-blank`, no DCO): `references/cloud-pi-native.md`.
