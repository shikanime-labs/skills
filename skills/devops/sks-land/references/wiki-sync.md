# Wiki Sync on Landing

Mechanics for the post-merge wiki step: existence probes, staleness
discovery, and the author/signing walls on wiki and plain repos.

## Wiki existence and the surface call from grep hits

Before any wiki work, probe existence with the git endpoint, not the REST
pages endpoint: `git ls-remote https://github.com/<org>/<repo>.wiki.git HEAD
</dev/null` — a returned sha means pages exist. The REST
`gh api repos/<org>/<repo>/wiki` 404 is NOT proof of no wiki: it can 404 on a
repo whose `.wiki.git` carries live pages, so never skip the wiki step on the
REST 404 alone. The failure is not always loud — a REST page GET
(`repos/<org>/<repo>/wiki/<Page>`) can also return **empty content with no
error** while the page exists in `.wiki.git`, and a `2>/dev/null` pipe turns
that into silent nothing that reads like "page missing". Treat every non-git
wiki read as inconclusive; page content is only ever settled from the clone
(or `git ls-remote` for bare existence). `has_wiki: true` on the repo API is not
proof either — it is a
settings toggle that stays true after every page is deleted (or when pages
were never created). Only a failed git probe (`.wiki.git` unreachable) makes
the whole wiki step a skip, recorded as such, not a gap (many org repos have
no wiki; never clone blind). An existing scratch wiki clone makes the probe
free: `git ls-remote origin HEAD` in it is the same check.

Before grepping, refresh the clone: a leftover scratch wiki clone from an
earlier session can be behind, and the missing commit may already carry the
sync — judge staleness only against the fetched head (`git fetch` +
`git pull --ff-only origin master`; `git reset --hard` is approval-BLOCKED
unattended). A page that already documents the new doctrine is a recorded
SKIP, not a gap to re-edit.

**Re-fetch before every wiki push.** A parallel landing pass can create the
same page between your clone and your commit; a full-file write then either
clobbers their content or dies non-fast-forward. Immediately before
committing, `git fetch` and diff the remote page against your draft — when
the page already exists remotely, apply only your semantic delta onto the
fetched file, never overwrite the whole file. And a push answering
`Everything up-to-date` right after your commit attempt means the commit
never landed (check signing per `git-ssh-signing`), not that the sync
happened.

**Index links are not pages.** A `Home.md` entry pointing at a page proves
only that the index was edited — the page file itself can be missing (a prior
partial sync added the index line and never pushed the page). When any
criterion or plan requires a wiki page to exist, verify the file in the clone
(`git ls-files`), never the index listing; a missing page file is a gap
to fill in the same landing sweep, and a fresh shallow clone is the honest
read-back of what the wiki actually serves.

When deciding whether a landing has a wiki surface, grep the wiki clone for
the changed topic, then READ each matched line before editing — a hit proves
keyword overlap, not coverage. If the page documents a different feature that
merely shares the keyword (e.g. comment commands that still support a tool
whose docs section the PR deleted from the repo), the correct call is SKIP,
with the reason recorded. Only edit pages that document the changed behavior
itself.

## Finding which wiki pages a merge made stale

Grep the cloned wiki for the section headings and commands the merged diff
REMOVED (the deleted `## ...` headers and tool names from the diff), not just
pages that link to the changed file — a page still teaching deleted content is
the stale one, and a bare link to the file is not. Also grep for the OLD
literal values the diff replaced (option defaults, endpoints, FQDNs, ports):
docs routinely quote a default verbatim, and no CI catches a page documenting
the superseded value. Fix those pages in the same landing sweep.

After a path-restructure landing, grep for the OLD path with a left boundary
and a new-path exclusion — `grep -rn -E '(^|[^/])hosts/' --include='*.md' . |
grep -v 'modules/nixos/hosts\|modules/darwin/hosts'`. The boundary matters
because every occurrence of the NEW path contains the old path as a
substring (`modules/nixos/hosts/` matches a naive `hosts/` grep), so the
naive form drowns the real stragglers in false hits and the surface call
turns into noise; the exclusion list names the exact new prefixes so pages
already migrated are visible as clean. Read each remaining hit before
editing — the `grep -v` narrows, it does not prove staleness.

## Commit author identity and push walls (wiki and plain repos)

Author wiki-repo commits with:

```bash
git -c user.name="Shikanime Deva" \
  -c user.email="22115108+shikanime@users.noreply.github.com"
```

Pushes authored with the private-email identity are rejected by GH007
noreply enforcement. The same wall fires on **plain-repo** pushes, and GH007
checks the COMMITTER email too: `commit --amend --author=<noreply>` alone is
still rejected because the committer keeps the private default. Set both
sides at once (`GIT_AUTHOR_EMAIL=<noreply> GIT_COMMITTER_EMAIL=<noreply>
git commit`, or `-c user.email=<noreply>` on a fresh commit) using the active
account's noreply form. The forced-signing failure below is global git
config, not wiki-specific: a plain-repo commit can die with `failed to write
commit object` while a chained `git push` still exits 0 — on a new branch
that push creates the ref at the BASE sha, so the branch exists on origin
with none of the work on it. Settle every push with `git ls-remote` before
opening the PR; `gh pr create` on such a ref dies with `No commits between
main and <branch>`, which is the silent-commit signature, not a gh bug. Also
disable signing with `-c commit.gpgsign=false` AND
the `commit` subcommand's `--no-gpg-sign` flag: the
host's git config forces ssh-format commit signing, and in unattended
sessions the signer is unreachable two ways — the agent socket is gone
("Couldn't get agent socket?") or the configured signingkey path does not
exist on this node ("Couldn't load public key <sops path>: No such file or
directory?"). Both print "failed to write commit object", the commit writes
nothing, and a chained `git push` still exits 0 pushing nothing — never trust
the push exit. `--no-gpg-sign` is a `commit` SUBCOMMAND option, not a git
option — placed beside the `-c` flags it dies with "unknown option" before
any commit is attempted. Full form: `git -c user.name="..." -c
user.email="..." -c commit.gpgsign=false commit --no-gpg-sign -m ...`. Wiki
pushes bypass review, so an unsigned wiki commit is
accepted. Clone the wiki into a fresh uniquely-named scratch dir
(`rm -rf` cleanup is approval-blocked unattended; `mkdir -p` the scratch root
first — it may not exist yet), push with stdin guarded
(`</dev/null`), and settle success by read-back: local HEAD sha ==
`git ls-remote origin HEAD`.
**Push labs wikis over the SSH remote** — anonymous https clone reads fine
but the https token is refused on push: `git remote set-url origin
git@github.com:<org>/<repo>.wiki.git` and prefix the push with
`GIT_SSH_COMMAND="ssh -o BatchMode=yes"`. The machines and the Hermes image
already know GitHub's host key. On `Host key verification failed`, stop and
report it: never pass `StrictHostKeyChecking=accept-new` or `no`.
To sign the wiki commit anyway, sign per-command with the registered key
(`git -c gpg.format=ssh -c user.signingkey=~/.ssh/id_ed25519 commit -S`) —
the sops signingkey path fails `invalid format` on this node (see
`git-ssh-signing`). The wiki repo's REST commits API 404s — no signature or
verification read-back exists; the `git ls-remote` sha match against local
HEAD is the only landing evidence.
