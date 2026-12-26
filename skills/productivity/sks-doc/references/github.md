# GitHub Wiki Commands

The GitHub mechanics the documentation procedure names — the wiki flag
flip, the first-page web UI step, the page-creation API gap, and the
wiki git remote used to seed and verify pages. Not needed at default
skill load; read it when enabling, creating, syncing or verifying a
wiki.

## Enable the wiki

Validate repo `R` (`OWNER/REPO`) per `sks-harness` `references/shikanime.md`, then:

```bash
gh api repos/OWNER/REPO --jq .has_wiki          # probe
gh repo edit OWNER/REPO --enable-wiki           # flip if false
gh api repos/OWNER/REPO --jq .has_wiki          # verify: true
```

The flag is API-settable; the first page is not.

## Create the first page (web UI, once)

Open `https://github.com/OWNER/REPO/wiki` in a browser and create
`Home` with a one-line index. No REST or GraphQL endpoint covers page
creation: REST `repos/.../wiki/pages` 404s and GraphQL has no wiki
mutations or types (introspected). A browser-automation version of the
same step lives in `references/wiki-home-cdp.md`.

## Sync pages over the wiki git remote

The `.wiki.git` remote does not exist until a page exists — a clone
404 before then is expected; do not retry it.

```bash
git clone git@github.com:OWNER/REPO.wiki.git && cd REPO.wiki.git
# pages are *.md files at the repo root; Home.md is the index
$EDITOR Home.md Page.md
git add . && git commit -m "Add <page>" && git push
```

Wiki pushes bypass branch protection, rulesets and PR review entirely —
that is the accepted trade-off for rendered, searchable, per-repo pages.

## Verify

```bash
git -C REPO.wiki.git log --oneline -1        # push landed
git ls-remote git@github.com:OWNER/REPO.wiki.git HEAD
gh api repos/OWNER/REPO --jq .has_wiki # true (flag: gh repo edit --enable-wiki)
# open https://github.com/OWNER/REPO/wiki — Home renders and lists pages
```
