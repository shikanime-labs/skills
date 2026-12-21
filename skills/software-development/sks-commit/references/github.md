# GitHub Merge and Read-Back Mechanics

Read when a squash merge must carry an explicit message, when a pushed or
landed commit must be read back from the API, or when a push or a review
is refused; the commit procedure and its gates stay in `SKILL.md`.

## Pass the squash message explicitly

Never rely on GitHub's auto-concatenation of branch commits. A merge
queue takes no merge-time message at all, and the PR body does not rescue
it either; only an explicit `-t`/`--body-file` off the queue does:

```bash
gh pr merge <M> --repo <org>/<repo> --squash \
  -t "<plain-English subject> (#<PR number>)" \
  --body-file <file>   # coherent body; no * bullets, no ----- separators;
                        # exactly one Automata co-author trailer — append
                        # only if the body does not already carry it
```

`-m` is the `--merge` strategy boolean, not a message flag —
`gh pr merge -m "subject" -m "body"` fails with "accepts at most 1 arg(s)".

## Subject length

GitHub's `messageHeadline` truncates the first line at 72 bytes with `…`,
breaking title-parity checks downstream — hence the subject limit in
`SKILL.md`.

## Read a landed commit back

A stamp under a third identity is invisible in `jj log` and surfaces only
on the landed commit; after any force-push from a jj workspace, read the
remote ref's commit from the API and treat that, not `jj log`, as what
landed:

```bash
gh api repos/<org>/<repo>/commits/<sha> --jq \
  '{author: .commit.author, committer: .commit.committer,
    verified: .commit.verification.verified, parent: .parents[0].sha}'
```

On a `required_signatures` repo the pushed commit must come back
`verified: true`.

## Refusals

- **GH007 push rejection: private email in the author.** A push fails
  with `GH007: Your push would publish a private email address` when the
  commit author email is the account's private address (the default
  `user.email` on fresh clones). Fix by rewriting the author (the amend
  in `SKILL.md`), never by touching GitHub email settings.
- **Self-authored PRs cannot self-approve.** On repos whose CODEOWNERS
  gate is an org team such as `* @<org>/<team>`, `gh pr review --approve`
  on your own PR dies with GraphQL `Can not approve your own pull
  request` even when branch protection is absent (protection API 404 ≠
  no gate). A verbal `lgtm` from the operator authorizes
  `gh pr merge --squash --admin`; never admin-bypass a security-sensitive
  change (ACLs, grants) without it.

## Repo hook detection

Probe the repo's enforcement before the first commit:

```bash
ls .gitlint .commitlintrc* commitlint.config.* 2>/dev/null
grep -rl "Signed-off-by" .github/ 2>/dev/null
```

## commitlint gate on the stored description

```bash
jj log -r @ --no-graph -T 'description' > /tmp/msg.txt
npx --no-install commitlint --edit /tmp/msg.txt
```

Exit 0 is the proof.

## GH007 private-email author fix

A push failing `GH007: Your push would publish a private email address`
is fixed by rewriting the author, never by touching GitHub email
settings:

```bash
git commit -q --amend \
  --author="<Org Author Name> <org-author@users.noreply.github.com>" \
  -m "$(git log -1 --pretty=%B)
Co-authored-by: Automata <automata@shikanime.studio>"
git push origin <branch>
```
