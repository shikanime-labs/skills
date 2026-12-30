---
name: sks-commit
description: >-
  Use when committing in a target-org repo: plain-English imperative titles and
  repo-enforced hooks such as gitlint or DCO win.
user-invocable: false
version: 0.7.4
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-edit
  hermes:
    tags:
      - git
      - commit
    related_skills:
      - sks-review
      - sks-dev
      - sks-pr
      - sks-harness
      - sks-edit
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

- Any commit in a target-org repo. For shikanime-org conventions (author
  identity, squash hazard), read `references/shikanime.md` when operating in a
  shikanime org. For cloud-pi-native commitlint rules (French org, conventional
  English commits with `body-leading-blank`), read
  `references/cloud-pi-native.md` when committing in that org.

## Prerequisites

- Working tree in target repo; `gh` authenticated.
- Branches push to `origin`, the cloned org repo. Where the local path and
  the gh remote disagree, trust the gh remote (the org remote split — see
  `sks-harness` `references/shikanime.md`).
- git repos: push the first time with `git push -u origin <branch>` to set
  tracking.

## Commit style when no hook enforces otherwise

Prose mechanics for the message (free-text body, full URLs in `Related:`,
one clean trailer block, no formatter runs) are owned by
`sks-edit` `references/github-text.md`. This skill owns the commit-specific
shape:

- **Subject casing**: sentence case — first word capitalized, the rest lowercase
  except proper nouns and skill names spelled as in the catalog. Example:
  use `sks-comment`, never `SKS-Comment`. No Title Case, no ALL-CAPS.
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
  One logical fix per commit. Subject ≤ 72 chars — GitHub
  truncates a longer first line at 72 bytes with `…`, breaking
  title-parity checks downstream (`references/github.md`).
  - Good: `Force NFS v4.0 on RWX StorageClasses` + trailer.
  - Bad: `fix: force nfs v4.0` — the conventional prefix is not used here.
- **Doc repos**: `doc:` prefix, else same shape. No `(...)` in titles/labels.
- **No hook, no template — measure the repo's own norm first**: read
  the last ~30 non-merge subject lines before drafting. Do they carry
  prefixes at all, what length do they cluster at, are scopes used
  consistently? Draft to the measured norm — the convention lives in
  the history, never in a guessed rule.

## Org commit envelope

Org fact (author identity, trailers, the squash-merge default that can
stamp the approver into the author set): `references/shikanime.md`.

## Squash / multi-commit hygiene

`git rebase -i` squashes and a GitHub squash merge emit INTERNAL artifacts —
strip before commit/merge:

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
  either — only an explicit body file passed off the queue does (the
  merge command and its flag trap: `references/github.md`).

## Repo-enforced overrides

```bash
ls .gitlint .commitlintrc* commitlint.config.* 2>/dev/null
grep -rl "Signed-off-by" .github/ 2>/dev/null
```

- A gitlint-enforced repo enforces a **body** under B6, "body message is
  missing", a `Signed-off-by` under CC1, and **body lines ≤ 80 characters**
  under B1 — a long body line fails the commit even when the subject is
  fine, so wrap the body instead of lengthening it. A commit with both + no
  `Related:` passes. See `references/example-commit.md` for a filled example.
- PR↔commit parity: the PR title equals the commit subject and the PR body
  restates the commit message. The landed squash subject appends the
  `(#<PR number>)` suffix below, which parity excludes. Repo conventions
  (PR template, semantic-PR-title checks, commitlint rules) win — see
  `sks-pr`.
- Any repo with `commitlint`: follow its config.

## Procedure

1. Stage only the intended files.

2. Commit with `-s` so the DCO sign-off is stamped, never hand-typed: three
   `-m` blocks = subject + body + co-author trailer ONLY:

   ```bash
   git commit -s \
     -m "<subject>" \
     -m "<body: what the atomic change does and why>" \
     -m "Co-authored-by: Automata <automata@shikanime.studio>"
   ```

   `-s` stamps exactly one `Signed-off-by` from the configured author; read
   the stored trailers after the commit instead of assuming. A sign-off
   typed into the message lands a SECOND one under a different email — two
   identities for one author, and a DCO check that rejects the duplicate
   after the push. Write only the co-author; let `-s` produce the sign-off,
   then read the stored trailers and expect exactly one of each.
   **The violation happens in the message, not at the commit command** — a
   hand-typed `Signed-off-by:` is the natural last line to append while
   drafting, and a plausible-looking address (the co-author's) is still the
   wrong identity. Draft the message with no sign-off line at all and grep
   it for `^Signed-off-by` before the commit; `-s` derives the trailer from
   the configured author. Confirm the result against the previous commit's
   own trailer, which is the address the repo accepts. Sign at commit time:
   a later `--amend` rewrites the commit the signature covered.

3. Gate the message against the repo's own linter, not against memory.
   Husky/commitlint hooks fire on `git commit`, but a hook-skipping commit
   (`--no-verify`) or an amend can slip a bad envelope through; read the
   STORED message back and run the linter on it:

   ```bash
   git log -1 --format=%B > /tmp/msg.txt
   npx --no-install commitlint --edit /tmp/msg.txt
   ```

   Exit 0 is the proof. Also grep the stored message for trailers the repo
   forbids, such as session footers or duplicated co-author — config and
   hooks may append trailers the hand-written file did not carry.

   Run the gate before the FIRST push, not after CI fails: the repo's CI
   lint job commitlint-checks every branch commit post-push, and a hook
   skipped locally surfaces only as a red check on the already-opened PR.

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

- Multi-line messages: `git commit -F <file>` reads the message from a file
  — write it to a scratch file first, same reason as the merge's body file
  (`references/github.md`): inline `-m` strings lose backticks and `$` to
  the shell.

- **Use `-F <file>`, not a string of concatenated `-m`**, when the body is
  French or carries non-ASCII punctuation — guillemets inside a shell
  command line break parsing before gh/git even run, and the whole compound
  command silently does nothing.

- Pushing a branch to the wrong remote — `origin` is the single push target.

- Forgetting `-u` on the first push → the branch carries no upstream; set
  it with `git branch --set-upstream-to=origin/<branch> <branch>`.

- Trailing period / lowercase start in subject — imperative, capitalized.

- Leaving `*` / `---------` squash artifacts or a self `Co-authored-by:` in
  a squashed message.

- **Signing under a non-default identity is set at commit time.** The
  author and the `Signed-off-by` are rendered from the git author config at
  `git commit` time, so the identity has to ride on the commit call:
  `git -c user.name="…" -c user.email="…" commit -s`. A bot-authored commit
  keeps its author under a human signing committer by carrying the author
  identity on the commit call (`--author` or the config flags) while the
  signing key supplies the committer. Then read author, committer, the
  signature verdict and the `Signed-off-by` count back from the API (query
  in `references/github.md`): a stamp under a third identity is invisible
  locally and surfaces only on the landed commit.

- **Identity precedence in git: command-line `-c` wins, then the
  environment, then repo-local and user-level config.** `GIT_AUTHOR_NAME` /
  `GIT_AUTHOR_EMAIL` and `GIT_COMMITTER_NAME` / `GIT_COMMITTER_EMAIL`
  outvote repo and user config, so a commit ends up authored by the machine
  default only when the call carries no identity flags at all. The identity
  that must stick rides the commit call:
  `git -c user.name="…" -c user.email="…" commit -s`. Pin the author
  explicitly when a user-level config would stamp a trailer the repo does
  not carry (a Gerrit `Change-Id`, a duplicated sign-off) — it lands in the
  stored message and only a read of the raw commit object exposes it.

- **An amend commits the staged index, not the working tree.** Re-stage
  every file you patched since the initial commit before
  `git commit --amend` — otherwise the amend silently carries the older diff
  and the force-push publishes only part of the change set. Verify
  absorption by comparing `git show --stat HEAD` against
  `git diff HEAD --stat`: an empty `git diff HEAD -- <intended file>` means
  everything is in the commit.

- **A follow-up `git commit --amend` re-renders the trailers under the
  CALLING identity — a one-line trailer append through a bare amend
  re-stamps a second sign-off under the default email.** Carry the identity
  on EVERY commit/amend call and assemble the co-author trailer into the
  message up front instead of appending with a follow-up amend; push the
  signed commit with `git push -u origin <branch>` and read the remote ref
  back.

- **An amend or sign after the first push rewrites the commit the remote
  branch already names, and a plain push refuses the non-forward move.**
  Push the rewrite with `git push --force-with-lease origin <branch>` —
  the lease fails if the remote moved since your last fetch, so re-fetch
  and re-decide instead of clobbering. Read the remote ref back
  (`git ls-remote origin refs/heads/<branch>`): the rewrite is the PR head
  only when the remote ref equals it; a refused push leaves the old sha
  there.

- **Push rejected for a private author email.** A push fails with the
  forge's private-email rejection (GitHub's error text is in
  `references/github.md`) when the commit author email is the account's
  private address (the default `user.email` on fresh clones). Fix by
  rewriting the author and the sign-off together, not by touching account
  email settings. The old sign-off names the private address, so drop it and
  let `-s` stamp the new one; the co-author trailer already in the message
  stays as it is:

  ```bash
  git log -1 --format=%B | grep -v '^Signed-off-by:' > /tmp/msg.txt
  git -c user.name="<Org Author Name>" \
    -c user.email="<org-author@users.noreply.github.com>" \
    commit -q -s --amend --reset-author -F /tmp/msg.txt
  git push origin <branch>
  ```

  Set the author identity at commit time (via `-c user.name=... -c
  user.email=...` or the envelope above) to avoid the amend round-trip
  entirely.

- **Self-authored PRs cannot self-approve.** On repos whose CODEOWNERS
  gate is an org team such as `* @<org>/<team>`, approving your own PR is
  refused by the forge even when branch protection is absent (the refusal
  and the protection read: `references/github.md`). Park the PR In
  Progress awaiting a human review; a verbal `lgtm` from the operator
  authorizes an admin squash merge (`references/github.md`) — never
  admin-bypass a security-sensitive change (ACLs, grants) without it.

## Verification

```bash
git log -1 --format=%B && git status
test "$(git log -1 --format=%s | awk '{ print length }')" -le 72
```

Read `references/catalog-format.md` when the commit touches a catalog
`SKILL.md`, a plugin or a script: the formatter gate and the partial-revert
check live there.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first.
- `sks-edit` `references/github-text.md` — prose mechanics this skill delegates.
- `sks-pr` — PR title/body derived from this commit, its source of truth.
- `sks-dev` — branch discipline this feeds into.
- cloud-pi-native commitlint rules (English conventional commits,
  `body-leading-blank`, no DCO): `references/cloud-pi-native.md`.
- `references/github.md` — the GitHub plane: squash-merge message passing,
  landed-commit read-back, and the push/review refusals.
- `references/git-recovery.md` — a git operation went wrong: stray commit on
  `main`, foreign WIP, rebase onto a moved trunk, folding edits into a pushed
  head.

## Execution ledger

Track one entry per work item in the execution ledger (`sks-task`).
