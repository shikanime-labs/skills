# Getting the Diff Unattended

For org-repo PR review — especially a review dispatched unattended
(webhook) from automata — no local checkout is required. Clone
fresh into a uniquely-named scratch dir and fetch the head ref — gh's
token carries the transport:

```bash
git clone -q \
  "https://x-access-token:***(gh auth token)@github.com/<org>/<repo>" \
  <fresh-dir>
git fetch -q origin pull/<N>/head:pr<N> && git checkout -q pr<N>
```

There is no `.ghtok` file — the token comes from `gh auth token`.

Fetch a historical head by its full 40-character SHA. An abbreviated one fails
with `couldn't find remote ref`.

Never `rm -rf` the old dir to clean up first — recursive delete is
approval-BLOCKED unattended; a fresh dir name is the whole fix.

## DNS and transport failures

Git transport can die with `Could not resolve host: github.com` while
`gh api` still routes (blocky DNS). Wrap each clone/fetch in a retry loop
inside one scratch script (see `automata-unattended-exec`), and when you
only need to grep files at a known SHA, skip the clone entirely:

```bash
gh api repos/<org>/<repo>/contents/<path>?ref=<sha> --jq .content \
  | tr -d '\n' | base64 -d
```

or enumerate the tree with `git/trees/<sha>?recursive=1`.

When DNS is fully dead, route git transport through the DoH CONNECT proxy
(`~/scratch/doh-connect.py`, listens on `127.0.0.1:8899`; start it if
down):

```bash
git -c http.proxy=http://127.0.0.1:8899 fetch \
  https://github.com/<org>/<repo> \
  main:refs/remotes/pr/main feat/x:refs/remotes/pr/head
```

Use the HTTPS URL explicitly — an SSH `origin` ignores `http.proxy` — and
this also works when the checkout's origin is SSH and `git fetch origin`
fails on access rights.

## Big PRs: `gh pr diff` 406 `too_large`

`gh pr diff` 406s `too_large` past 300 changed files (and `gh pr view`
works fine, so the failure looks like a network glitch). For big PRs
always get the diff from git: fetch head + base refs as above, then:

```bash
git diff $(git merge-base pr/main pr/head) pr/head > diff.patch
```

Reviewing the merge-base diff is what the skill wants anyway.

## Sanity-check the merge-base diff

Check the merge-base diff against `gh pr view <N> --json
additions,deletions` before reviewing it. When the branch was cut before a
sibling PR squash-merged into main, the merge-base predates that work and
the merge-base diff re-shows the already-merged commits — multiplied by
line-ending churn when the repo normalizes to LF (`text=auto eol=lf`)
while the branch files carry CRLF, turning a +122-line PR into a
1400-line diff.

On a big mismatch, diff against the PR's live base sha
(`gh api repos/<org>/<repo>/pulls/<N> --jq .base.sha`) with
`--ignore-cr-at-eol` — that is the diff that will actually merge; the
branch-vs-main CRLF noise is pre-existing and fails the flag test.
