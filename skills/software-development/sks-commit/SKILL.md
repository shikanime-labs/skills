---
name: sks-commit
description: >-
  Use when committing in a target-org repo: plain-English imperative titles and
  repo-enforced hooks such as gitlint or DCO win.
user-invocable: false
version: 0.8.0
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

The repo's own hooks (gitlint, commitlint, DCO) always win over the defaults
below. Detect them before the first commit:

```bash
ls .gitlint .commitlintrc* commitlint.config.* 2>/dev/null
grep -rl "Signed-off-by" .github/ 2>/dev/null
```

Read when it applies:

- A shikanime org repo: `references/shikanime.md`, for the author identity and
  the squash hazard.
- A cloud-pi-native repo: `references/cloud-pi-native.md`.
- A catalog `SKILL.md`, plugin or script: `references/catalog-format.md`.
- A squash merge message, a landed commit's read-back, or a refused push:
  `references/github.md`.
- A stray commit on `main`, someone else's work in progress, a moved trunk, a
  pushed head to fix: `references/git-recovery.md`.

## Shape

- One logical change per commit.
- Subject: plain English, imperative, sentence case, no conventional prefix, no
  trailing period, 72 characters at most. Skill names keep their spelling:
  `sks-comment`, never `SKS-Comment`. A doc repo that uses `doc:` keeps it.
  - Good: `Force NFS v4.0 on RWX StorageClasses`
  - Bad: `fix: force nfs v4.0`
- Body: what the change does and why, wrapped at 80. The reason goes here, not in
  a code comment (`sks-edit` `references/text.md`).
- Exactly one co-author trailer, always:
  `Co-authored-by: Automata <automata@shikanime.studio>`. Add it only when the
  message does not carry it yet, and never add yourself.
- `Signed-off-by` only where a hook or ruleset requires it, and exactly one.
- No hook and no template: read the last 30 subjects and follow what they do.
- The PR title equals the commit subject, and the PR body restates the message.

A gitlint repo also enforces a body (B6), a `Signed-off-by` (CC1) and body lines
≤ 80 characters (B1). `Related:` takes full URLs, never a bare `#N`. A filled
example is in `references/example-commit.md`. Prose rules are in `sks-edit`
`references/github-text.md`.

## Commit

1. Stage only the intended files, by name.

2. Let `-s` write the sign-off. Never type one: a typed line becomes a second
   sign-off under another address, and the DCO check rejects the pair.

   ```bash
   git commit -s \
     -m "<subject>" \
     -m "<body>" \
     -m "Co-authored-by: Automata <automata@shikanime.studio>"
   ```

   Use `git commit -s -F <file>` when the message has backticks, `$`, or
   non-ASCII punctuation. The shell can drop the whole command silently.

3. Read the stored message back, since hooks and settings can append trailers.
   Expect one co-author and one sign-off, then run the repo's linter on it
   before the first push:

   ```bash
   git log -1 --format=%B > /tmp/msg.txt
   npx --no-install commitlint --edit /tmp/msg.txt   # commitlint repos
   ```

Pushing is `sks-dev`.

## Squash

Before the commit or merge, strip what a squash leaves behind: `*` bullets for
the old subjects, `---------` separators, and repeated trailers. The final
message is one subject, one body and the right trailers.

GitHub rebuilds the co-author block of a squash merge from commit authorship, so
the trailer on the branch may or may not survive, and a merge queue takes no
message at all. Off the queue, pass the message as a file
(`references/github.md`). On the queue, check the landed trailers and report a
drop.

## Pitfalls

- **An amend commits the staged index, not the working tree.** Stage every file
  you changed again first, or the force-push publishes the old version. An empty
  `git diff HEAD -- <file>` proves the file is in.

- **An amend signs under the calling identity.** A bare amend can add a second
  sign-off under the default email. Pass the identity on every commit and amend:
  `git -c user.name="…" -c user.email="…" commit -s`. Command-line `-c` for
  `user.*` beats config, but `GIT_AUTHOR_*` and `GIT_COMMITTER_*` in the
  environment beat both.

- **A bot-authored commit with a human signer** carries the author with
  `--author`, and the signing key supplies the committer. Read author, committer
  and signature back from the API: a wrong third identity does not show locally.

- **A rewrite after the first push** is refused by a plain push. Use
  `git push --force-with-lease origin <branch>`, then check that
  `git ls-remote origin refs/heads/<branch>` equals `HEAD`. When the lease fails,
  fetch and decide again.

- **A dead pre-commit config blocks every commit.** `.pre-commit-config.yaml` is
  often a link to a store path, and `config file not found` means that the target
  is gone. Copy it into a new worktree with `cp -L`. When it is gone for the
  whole repo, commit with `PREK_ALLOW_NO_CONFIG=1` and let CI check.

- **Push refused for a private email.** Rewrite the author and the sign-off
  together, never the account's email settings:

  ```bash
  git log -1 --format=%B | grep -v '^Signed-off-by:' > /tmp/msg.txt
  git -c user.name="<Org Author Name>" \
    -c user.email="<org-author@users.noreply.github.com>" \
    commit -q -s --amend --reset-author -F /tmp/msg.txt
  ```
