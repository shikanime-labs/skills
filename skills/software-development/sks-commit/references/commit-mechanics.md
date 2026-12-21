# Commit Mechanics

The concrete tool recipes behind `SKILL.md`'s commit rules: hook
detection, the commitlint gate on a stored description, the merge-time
message, and the GH007 author fix. Read when running one of them.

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

## Merge-time message

```bash
gh pr merge <M> --repo <org>/<repo> --squash \
  -t "<plain-English subject> (#<PR number>)" \
  --body-file <file>   # coherent body; no * bullets, no ----- separators;
                        # exactly one Automata co-author trailer — append
                        # only if the body does not already carry it
```

`-m` is the `--merge` strategy boolean, not a message flag —
`gh pr merge -m "subject" -m "body"` fails with "accepts at most 1 arg(s)".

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
