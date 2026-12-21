# gh CLI Gaps and Envelope Pitfalls (Installed Build)

## Contents

- [Flag gaps](#flag-gaps)
- [Body envelopes](#body-envelopes)
- [Head-branch immutability and re-pointing](#head-branch-immutability-and-re-pointing)
- [Inline review comments (PR #2807)](#inline-review-comments-pr-2807)
- [Web diff padding and the 422 commits lag](#web-diff-padding-and-the-422-commits-lag)
The installed `gh` (≥ 2.0) rejects some flags the online docs imply exist —
and some failures are silent or misleading. Verified on this machine.

## Flag gaps

- `gh pr create --json ...` → `unknown flag: --json`. `gh pr create` has no
  `--json` output flag. Recovery: create without it, then resolve the number
  via `gh pr list -R <org>/<repo> --head <branch> --json number,url,state`
  (or read the URL `gh pr create` prints), and verify head with
  `gh pr view <number> -R <org>/<repo> --json headRefOid`.
- `gh pr view --head-ref <branch>` → `unknown flag: --head-ref`. `gh pr view`
  takes a PR number, URL, or branch name as a positional arg. Recovery:
  `gh pr view <number> -R <org>/<repo> --json headRefOid` compared to
  the local commit id
  (`jj log -r @ -T 'commit_id.short()'`).
- `gh pr create --label <name>` → `could not add label: '<name>' not found`.
  Repo labels may be restricted — omit `--label` unless the label is known
  to exist; triage adds labels after open.
- `gh pr create` fails inside a jj isolation workspace ("not a git
  repository") — gh resolves the remote from the local checkout, which a
  `jj workspace add` sibling lacks. Do NOT cd back into the clone; pass the
  repo explicitly: `gh pr create -R <org>/<repo> --head <owner>:<branch> ...`.
  Same for any `gh` subcommand that infers the remote locally.
- `gh pr create` stdout can be EMPTY on success (or print only a URL without
  the number). If `gh pr list` confirms creation, do not retry.
- Landing read-back after create/merge: `gh pr view <n> -R <org>/<repo>
  --json state,url,headRefOid`; the push command's own success lines prove
  nothing.
- GraphQL can be rate-locked (point budget: `gh api graphql` returns
  `RATE_LIMIT "API rate limit already exceeded"`) while REST still has
  quota (`gh api rate_limit` shows healthy `.resources.core` but near-zero
  graphql remaining). Every `gh pr` subcommand fails through GraphQL's
  "check for existing pull request" preflight (skills #433). Recovery:
  create via REST —
  `gh api repos/<org>/<repo>/pulls -X POST --input payload.json` with
  `{"title", "head", "base", "body", "draft"}` (`head` = the plain branch
  name when the branch lives on the org repo itself; `shikanime:<branch>`
  422s with "invalid head"). The same GraphQL lock also blocks
  `gh pr ready` (draft flip is GraphQL-only; REST PATCH on the PR echoes
  `draft` back unchanged — even with healthy quota (skills #434); only the
  CLI `gh pr ready <n>` (GraphQL) flips it, and CI
  jobs that skip draft PRs arm only after the flip lands.
- `gh issue create` fails through the same GraphQL preflight with the same
  "API rate limit already exceeded" while REST create still works:
  `gh api repos/<org>/<repo>/issues -X POST --input payload.json` with
  `{"title", "body"}` (skills #432).
- Bulk label mutations through `gh issue edit` / `gh pr edit --add-label`
  fail under the same GraphQL point lock ("API rate limit already exceeded
  for user ID …") while REST still has quota. Drive label backfills through
  `gh api repos/<org>/<repo>/issues/<n>/labels -X POST -f "labels[]=<name>"`
  instead: the endpoint is additive and idempotent, so a re-entrant plan
  file can retry failed rows without duplicating labels. A batch can start
  green and exhaust its GraphQL budget partway through, so re-list labels
  at the end rather than trusting the first writes' exit codes.
- `gh pr view --json draft` → `Unknown JSON field: "draft"`. The field is
  `isDraft` (`gh pr view <n> --json isDraft`); the REST field stays `draft`
  (`gh api repos/<org>/<repo>/pulls/<n> --jq .draft`) (skills #434).

## Body envelopes

- NEVER pass issue/PR bodies inline via `--body "..."`. Shell expansion
  silently mangles Markdown with backticks/`$`: an inline `gh issue create
  --body "..."` exited 0 while creating NOTHING
  (backticked spans executed as commands), and `gh pr create --body` shipped
  a truncated body with the `Closes #N` footer lost. Always write the body
  to a file and pass `--body-file`.
- Corollary: after creation, RE-READ the stored body
  (`gh issue view N --json body` / `gh pr view N --json body`) — the success
  line proves nothing. `--json body` may also show a truncated body even
  after `--body-file`; if it shows an empty or placeholder string, the
  create/push call failed silently.

## Head-branch immutability and re-pointing

A PR's HEAD BRANCH IS IMMUTABLE after creation. `gh pr edit` has no
`--head` flag, and GraphQL `updatePullRequest`

rejects `headRefName` (`argumentNotAccepted`). To move an existing PR onto
refactored work, RE-POINT THE PR'S EXISTING BRANCH:

```bash
# sideways/backwards needs the flag
jj bookmark set <pr-branch> -r @ --allow-backwards
jj git push --remote origin -b <pr-branch>           # "move sideways from ..."
gh pr view <n> --json headRefName,headRefOid,state,mergeable  # headRefOid == @
```

Plan for this BEFORE pushing a scratch branch: if the work restructures an
existing open PR, build it directly on that PR's branch from the start — a
second bookmark cannot be attached to the PR later.

### Remote-ref verification (trust `ls-remote`)

A push can silently no-op when the tracking ref is stale. Verify the remote
ref actually moved:

```bash
git ls-remote origin refs/heads/<branch>     # bare remote SHA
gh pr view <n> --json headRefOid             # must equal the local commit id
```

Trust `ls-remote` over `jj log -T commit_id` substring matching (graph glyphs
cause false mismatches). A force-push that lands `origin/main`'s SHA as the
PR head collapses the diff and auto-closes the PR — reopen it; the reopened
PR re-attaches the new head. Expect `mergeable: UNKNOWN` right after a
force-push; `sleep 8`, re-check until MERGEABLE.

### Credential helper chain (osxkeychain → manager → gh auth git-credential)

On macOS with multiple GitHub accounts, the helper chain can route through
the wrong account. `gh auth status` reads `~/.config/gh/hosts.yml` while
`gh auth git-credential` reads from the ACTUAL helper in the git config
chain — often `~/.config/gh-agent/hosts.yml` on nix-managed machines. When
`git credential fill` returns the wrong account:

```bash
git config --list | grep credential.helper     # which helper script runs
git credential fill <<EOF                      # verify the account returned
host=github.com
protocol=https
EOF
```

Update the config file the helper reads (keep both hosts.yml files in sync).

### ghstack-shaped stacks (accounts IdP work, PRs #306–#327)

The stack refs `gh/shikanime/N/{base,head,orig}` exist except `orig` →
`ghstack submit`/`checkout` are broken for it ("poisoned commit"). Stack NEW
work as a plain PR with `--base gh/shikanime/<tip#>/base`; GitHub retargets
it to main automatically as lower PRs land. Landing a stacked PR into its
stack base with `gh pr merge --squash --admin` works fine.

## Inline review comments (PR #2807)

`comments` MUST arrive as a JSON array. `gh api -F 'comments=@file.ndjson'`
sends the file's text as a string (422 "is not an array" even for a valid
array file). Compose the whole payload with jq and pass `--input`:

```bash
jq -n --arg commit "$COMMIT" --rawfile body body.md \
  --slurpfile comments comments.json \
  '{commit_id:$commit,event:"COMMENT",body:$body,comments:$comments[0]}' \
  > payload.json
gh api repos/<org>/<repo>/pulls/<n>/reviews --input payload.json
```

`REQUEST_CHANGES` is rejected with `422 "Review Can not request changes on
your own pull request"` when the gh account authored the PR. Fallback:
`event=COMMENT` and carry the verdict via severity labels in each inline
body (`**bloquant**`/`**important**`/`**nit**`). Verify anchors on the
PULL-level endpoint (`pulls/<n>/comments`) — the reviews-list endpoint
omits `line`/`side`.

## Web diff padding and the 422 commits lag

GitHub's web diff pads file context — never size a PR from it. Re-measure
with `gh pr view <n> --json files` / `jj diff -r <branch> --git --stat`.
Narrow title + large stat = scope-creep check against `main@origin`.

A commits endpoint that 422s with `files: null` right after a push is
read-after-write lag, not a bad push — the compare endpoint is consistent:
`gh api "repos/<org>/<repo>/compare/<base>...<head>" --jq
'.files[].filename'`.
