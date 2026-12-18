---
name: sks-commit
description:
  "Use when committing in a target-org repo: plain-English imperative titles
  and repo-enforced hooks such as gitlint or DCO win."
version: 0.5.7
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

Commit in the target org's repos. Repo-enforced hooks such as gitlint,
commitlint, and DCO ALWAYS win over the defaults below — detect them per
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
- Branches push to `origin`, the cloned org repo. Where the local path and
  the gh remote disagree, trust the gh remote (the org remote split — see
  `references/shikanime.md`).
- jj repos: `jj bookmark track <branch> --remote=origin` before any push.

## Commit style when no hook enforces otherwise

Prose mechanics for the message (free-text body, full URLs in `Related:`,
one clean trailer block, no formatter runs) are owned by
`sks-edit` SKILL.md. This skill owns the commit-specific
shape:

- **Subject casing**: sentence case — first word capitalized, the rest lowercase
  except proper nouns and skill names spelled as in the catalog. Example:
  use `sks-moderate`, never `SKS-Moderate`. No Title Case, no ALL-CAPS.
- **Code repos**: plain English, imperative, capitalized title, **no prefix**.
  The body explains the atomic change: what it does and why, in the commit
  message — never in code comments. Zero comments by default: extract a
  subfunction or named intermediate instead; a comment passes only the
  unreachable-fact bar (workaround trick, algorithm source, external
  service error quirk, non-obvious invariant) in
  `skills/software-development/sks-edit/references/text.md`. One co-author
  trailer ALWAYS, by default:
  `Co-authored-by: Automata <automata@shikanime.studio>` — the agent's
  cross-org identity, not an org fact.
  One logical fix per commit. Subject ≤ 72 chars — GitHub's
  `messageHeadline` truncates the first line at 72 bytes with `…`, breaking
  title-parity checks downstream.
  - Good: `Force NFS v4.0 on RWX StorageClasses` + trailer.
  - Bad: `fix: force nfs v4.0` — the conventional prefix is not used here.
- **Doc repos**: `doc:` prefix, else same shape. No `(...)` in titles/labels.

## Org commit envelope

Org fact (author identity, trailers, the squash-merge default that can
stamp the approver into the author set): `references/shikanime.md`.

## Squash / multi-commit hygiene

`jj squash` / `gh pr merge --squash` emit INTERNAL artifacts — strip before
commit/merge:

- `*` bullet lines separating former descriptions.
- `---------` separators where descriptions overlapped. Final message = exactly
  one plain-English subject + the correct trailers:
- Exactly ONE Automata co-author trailer,
  `Co-authored-by: Automata <automata@shikanime.studio>`, always — the
  agent's cross-org identity, not conditional on the org. The append is
  idempotent: add the trailer only when the assembled message does not
  already carry it — an append onto a body that includes it lands two
  as in PR #536. Never a self
  `Co-authored-by:` or repeated `Signed-off-by:`.
- `Signed-off-by: <user>` only where a hook/ruleset requires DCO.
- Never rely on GitHub's auto-concatenation of branch commits — pass it
  clean. Under the org squash-merge default the generated body regenerates
  the co-author block from commit authorship, so the branch trailer is a
  coin flip, and a merge queue takes no merge-time message at all
  (mechanism: `references/shikanime.md`); the PR body does not rescue it
  either — only an explicit `-t`/`--body-file` off the queue does:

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

- A gitlint-enforced repo enforces a **body** under B6, "body message is
  missing", and a `Signed-off-by` under CC1. A commit with both + no
  `Related:` passes. See `references/example-commit.md` for a filled example.
- PR↔commit parity: the PR title equals the commit subject and the PR body
  restates the commit message. The landed squash subject appends the
  `(#<PR number>)` suffix below, which parity excludes. Repo conventions
  (PR template, semantic-PR-title checks, commitlint rules) win — see
  `sks-pr`.
- Any repo with `commitlint`: follow its config.

## Procedure

1. Stage only the intended files.
2. Commit; three `-m` blocks = subject + body + co-author trailer ONLY —
   never a hand-written `Signed-off-by` when a later `jj sign` will run:

```bash
jj describe -m "<subject>" \
  -m "<body: what the atomic change does and why>" \
  -m "Co-authored-by: Automata <automata@shikanime.studio>"
```

   `jj sign -r <rev>` stamps its own `Signed-off-by` only where the repo
   config renders it (`templates.commit_trailers`); read the stored
   trailers after the sign instead of assuming. Where it stamps, a sign-off
   typed into the description lands a SECOND one under a different email —
   two identities for one author, and a DCO check that rejects the
   duplicate after the push; where it does not, the describe below must
   carry the template or the push goes out with no sign-off at all. Write
   only the co-author; let the sign step produce the
   sign-off, then read the stored trailers and expect exactly one of each.
   **The violation happens in the message FILE, not at the commit command** —
   a hand-typed `Signed-off-by:` is the natural last line to append while
   drafting, and a plausible-looking address (the co-author's) is still the
   wrong identity. Draft the file with no sign-off line at all, grep it for
   `^Signed-off-by` before the describe, and derive the trailer instead:
   `jj describe --config
   'templates.commit_trailers="format_signed_off_by_trailer(self)"' --stdin
   < msg` renders it from the configured author. Confirm the result against
   the previous head's own trailer, which is the address the repo accepts.
   Sign LAST: it rewrites the commit id, so any later describe leaves a
   new commit the signature no longer covers.

3. Gate the message against the repo's own linter, not against `jj log`.
   Husky/commitlint hooks fire on `git commit`; a jj describe bypasses them,
   so `jj log -1` showing the message proves nothing about whether CI will
   accept it. Run the linter on the STORED description:

   ```bash
   jj log -r @ --no-graph -T 'description' > /tmp/msg.txt
   npx --no-install commitlint --edit /tmp/msg.txt
   ```

   Exit 0 is the proof. Also grep the stored description for trailers the
   repo forbids, such as session footers or duplicated co-author — jj config and
   hooks may append trailers the hand-written file did not carry.

   Run the gate before the FIRST push, not after CI fails: the repo's CI lint
   job commitlint-checks every branch commit post-push, and husky on a jj
   repo never sees a `jj describe` — a bad envelope surfaces only as a red
   check on the already-opened PR.

## Push / landing

See `sks-dev` for the push-to-origin and landing path. This skill owns the
commit only.

## Pitfalls

- Ignoring a repo hook → local commit rejected; detect first.

- **A dead pre-commit config blocks every commit before hooks run.**
  `.pre-commit-config.yaml` as a symlink to a garbage-collected store path
  makes `git commit` refuse with `config file not found:
  …pre-commit-config.yaml` — the wrapper's config check, not a hook
  failure. When copying config into a fresh worktree, `cp -L` it: a plain
  `cp` ships the broken symlink and the refusal persists. When the target
  is genuinely gone repo-wide, run the commit with `PREK_ALLOW_NO_CONFIG=1`
  (the error text names it) and let the repo's CI lint jobs be the gate —
  the hook chain is broken for every consumer, not just this worktree.

- `jj describe` takes no `-F` — `jj describe -F <file>` is a usage
  error. Feed the file on stdin: `jj describe --stdin < <file>`. Write the
  message to a scratch file first anyway, same reason as `--body-file`:
  inline `-m` strings lose backticks and `$` to the shell.

- **Use `--stdin`, not a string of concatenated `-m`**, when the body is
  French or carries non-ASCII punctuation — guillemets inside a shell
  command line break `eval` before gh/jj even run, and the whole compound
  command silently does nothing.

- Pushing a branch to the wrong remote — `origin` is the single push target.

- Forgetting `jj bookmark track <branch> --remote=origin` → push fails.

- Trailing period / lowercase start in subject — imperative, capitalized.

- Leaving jj `*` / `---------` artifacts or a self `Co-authored-by:` in a
  squashed message.

- A doubled `Signed-off-by` after `jj sign` — the hand-written one plus
  the auto-stamped one carry different emails; the push succeeds and only a
  trailer read on the landed commit exposes it. Never type the sign-off
  yourself in a jj repo that signs on commit with `jj sign` or `sign-on-push`.

- **Signing under a non-default identity is an ordering problem, not a config
  problem.** The sign-off name is rendered from `templates.commit_trailers` at
  `jj describe` time, so the identity has to ride on the describe call:
  `jj --config 'user.name="…"' --config 'user.email="…"' describe -r @ --stdin`.
  A `--config-file` carrying the same `[user]` block does not win over it.
  `jj sign` takes the committer from the same flags and rewrites the commit id,
  so the order is fixed: describe with the identity →
  `jj <identity> metaedit -r @ --update-author` → `sign` with
  `--config 'signing.behavior="own"'` LAST. Push with
  `--config signing.behavior=drop --config git.sign-on-push=false` so nothing
  signs a second pass. Then read author, committer, `verification.verified` and
  the `Signed-off-by` count back from the API: a stamp under a third identity is
  invisible in `jj log` and surfaces only on the landed commit.

- **Identity precedence in jj: command-line `--config` wins, then the
  environment, then repo-local and user-level config.** A checked-out repo's
  `~/.config/jj/repos/<repo>/config.toml` and the user-level settings are
  outvoted by `--config` and `JJ_USER`/`JJ_EMAIL` — probed on jj 0.48.0 — so a
  commit ends up authored by the machine default only when the call carries no
  identity flags at all. The identity that must stick rides the describe call:
  `jj --config 'user.name="…"' --config 'user.email="…"' describe --stdin`. Pin
  `--config 'templates.commit_trailers="format_signed_off_by_trailer(self)"'`
  when a user-level template would stamp a trailer the repo does not carry (a
  Gerrit `Change-Id`, a duplicated sign-off) — the template renders at describe
  time, so it lands in the stored message and only a read of the raw git object
  exposes it. `jj metaedit --update-author` flips the author to the CONFIGURED
  identity; scope it to identity corrections and pair it with
  `--update-author-timestamp` so the metadata change is not a no-op. A
  bot-authored commit keeps its author under a human signing committer by
  carrying the author identity on the describe call while the signing key
  supplies the committer.

- **A follow-up `jj describe` re-renders `templates.commit_trailers` under
  the CALLING identity — a one-line trailer append through a bare describe
  re-stamps a second sign-off under the default email.** Carry the identity
  and the pinned template on EVERY describe call and assemble the co-author
  trailer into the stdin message instead of appending with a follow-up
  describe; push the signed commit with `jj git push -b <bookmark>` — a
  plain `jj git push` prints "Nothing changed" because the bookmark ref
  already points at the signed commit.

- **`jj commit` on a bookmarked branch leaves the bookmark on the PARENT.**
  The new commit is a child of the old head, the bookmark still names the
  old head, and `jj git push -b <bookmark>` reports "Nothing changed" while
  the work sits unpushed above the ref. Repoint first
  (`jj bookmark set <branch> -r @-` right after the commit), then push and
  read the remote ref back.

- **A sign or describe after the first push rewrites the commit the remote
  bookmark already names, and `jj git push` refuses the non-forward move.**
  `--allow-backwards` belongs to the bookmark, never the push (`jj git push`
  rejects it). Read where the local bookmark points: when it already
  sits on the rewrite, a plain `jj git push -b <bookmark>` moves the
  remote sideways; only a bookmark still naming the old commit takes
  `jj bookmark set <bookmark> --allow-backwards -r <rewrite>` first.
  Re-run the message gate on a rewritten description before that push,
  then read the remote ref
  (`git ls-remote <repo>.git refs/heads/<bookmark>`): a filtered push
  output that reads like a refusal can follow a push that landed, and a
  refused push leaves the old sha there — the rewrite is the PR head only
  when the remote ref equals it.

- **`git cherry-pick` inside a jj workspace puts the picked commit under `@`.**
  jj snapshots it as the parent of the working copy, so `jj describe -r @` /
  `jj sign -r @` rewrite the EMPTY child while
  `git push origin HEAD:refs/heads/<branch>` ships the picked parent — local
  jj output then describes a commit nobody pushed. After any force-push from
  a jj workspace, read the remote ref and its commit from the API
  (`author`, `committer`, `verification.verified`,
  `parents[0].sha`) and treat that, not `jj log`, as what landed; on a
  `required_signatures` repo the pushed commit must come back `verified: true`.

- **GH007 push rejection: private email in the author.** A push fails with
  `GH007: Your push would publish a private email address` when the commit
  author email is the account's private address (the default `user.email`
  on fresh clones). Fix by rewriting the author, not by touching GitHub
  email settings:

  ```bash
  git commit -q --amend \
    --author="<Org Author Name> <org-author@users.noreply.github.com>" \
    -m "$(git log -1 --pretty=%B)
  Co-authored-by: Automata <automata@shikanime.studio>"
  git push origin <branch>
  ```

  Set the author identity at commit time (via `-c user.name=... -c
  user.email=...` or the envelope above) to avoid the amend round-trip
  entirely.

- **Self-authored PRs cannot self-approve.** On repos whose CODEOWNERS
  gate is an org team such as `* @<org>/<team>`, `gh pr review
  --approve` on your own PR dies with GraphQL `Can not approve your own
  pull request` even when branch protection is absent (protection API
  404 ≠ no gate). Park the PR In Progress awaiting a human review; a
  verbal `lgtm` from the operator authorizes `gh pr merge --squash
  --admin` — never admin-bypass a security-sensitive change (ACLs,
  grants) without it.

## Verification

```bash
jj log -1 --no-graph -T 'description' && jj status
test "$(jj log -r @- --no-graph -T 'description.first_line().len()')" -le 72
```

Catalog SKILL.md files are gated by `nix fmt` under MD013 at 80 columns — the
exception to the never-format rule that `sks-edit` states for
GitHub bodies. When an edit changes a line's length:

- Rewrap the WHOLE paragraph in one pass, each line under 80 by character
count. Moving the overflow one word onto the next line just relocates the
MD013 violation; the gate reports only the first overlong line per run.
- `--fail-on-change` reports a bare `formatting failures detected` with no
file or line. Run `nix fmt <file>` per file and read the `rumdl-check` block
for the `file:line:col` — it is the real message.
- Hand-wrapping is for reverting to a known-good form only. For new text,
run `nix fmt <file>` first and edit the result, so the gate is green before
the commit rather than after three rounds.
- Reverting a rule edit means restoring the ORIGINAL wrapping too: the bare
form of a sentence was wrapped differently from its qualified form, and
pasting the old words with the new line breaks fails the gate.

Editing a plugin or script alongside the rule: a partial revert that removes
a variable leaves its other uses behind — the diff shows the removal but the
success path still names it. Run the runnable check against the LIVE store
before pushing, with a case for every branch the revert touched; a passing
lint does not catch a `NameError` on the hit path.

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. The mapping file `sks-context` routes to for the harness in
  use carries the concrete primitives (execution ledger, board,
  delegation, scheduler, operator surface).
- `sks-edit` SKILL.md — prose mechanics this skill delegates.
- `sks-pr` — PR title/body derived from this commit, its source of truth.
- `sks-dev` — branch discipline this feeds into.
- cloud-pi-native commitlint rules (English conventional commits,
  `body-leading-blank`, no DCO): `references/cloud-pi-native.md`.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-context` for the ledger toolset of the harness in use.
`sks-task` routes the task notion.
