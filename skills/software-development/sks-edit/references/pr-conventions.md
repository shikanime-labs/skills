# PR Conventions

Org PR conventions and repo-class detection. `sks-pr` authors against them and
`sks-review` checks them. Read when authoring, revising, or reviewing an org PR.

## Org PR conventions

1. **Base** — `main` unless the default differs
   (`gh repo view <org>/<repo> --json defaultBranchRef`).
2. **Title** — commit subject (plain English / `doc:`), NO conventional prefix;
   parity with commit; casing: sentence case — no Title Case, no ALL-CAPS
   skill shorthands — per sks-commit.
3. **Body** — no fixed shape in this skill: query the repo for a PR
   template and use whatever GitHub presents — the probe in
   `references/github-text.md` covers both locations, the repo
   `.github/` and the org `.github` repo. When a template is found, fill
   every section it
   defines, keep its headings verbatim, and leave checklist boxes unchecked
   (`- [ ]`) for the human author. No template at any location: the
   fallback shape from `references/github-text.md` (Fallback
   Body Shapes). Content rules regardless of shape: the commit is the
   source of truth — restate its rationale, do NOT invent new; the issue
   link is NOT a body line — it is Development metadata created by the
   `addCloseIssueReferences` GraphQL mutation,
   which `sks-pr` runs. NEVER borrow the issue side's
   shape — that
   leak is a defect; reject and rewrite before opening. All prose rules —
   free text no-wrap, no formatter runs, `@` escaping, `#N` for standalone
   refs, Mermaid — are owned by
   `references/github-text.md`; load it when writing the body.
   - Two template rules hold even without loading the reference: (1) the
     probe covers both locations, the repo's `.github/` and the
     org `.github` repo — a repo-local-only `ls` is the known miss (PR
     #584 opened without the org template this way); (2) `gh pr create
     --body/--body-file` bypasses template auto-application — GitHub never
     presents the template, so the probe is its only source. Never draft
     the body before the probe returns.
   - Linkage is **many-to-many** (discussion, issue, comments, PR): a PR
     always solves an issue. After opening, create the Development link via
     `addCloseIssueReferences` — no closing keyword in the body. Auto-close is
     off (#301); close deliberately after final merge (verify N-of-N, then
     `gh issue close`) — `sks-land` owns it.
4. **Head** — the bare `--head <branch>`; push to `origin` only. Add the
   `<org>:` prefix only when the branch lives in a fork.
5. **Parity** — PR title MUST equal commit subject; PR body MUST restate the
   commit message; no added rationale (see `sks-commit`). When the queried
   template fixes the body shape, the template wins and the commit's
   rationale maps into its sections — parity holds at the content level.

## Repo-class detection (adapt, don't assume)

Probe the target repo before enforcing any single org's rules elsewhere
(the PR-template probe is in `references/github-text.md`):

```bash
REPO=<org>/<repo>
gh api repos/$REPO/branches/main/protection >/dev/null 2>&1 \
  && echo "protected" || echo "no protection"
grep -rilE "commitlint|release-please|@commitlint" . \
  --include=package.json --include=*.cjs --include=*.json 2>/dev/null \
  | grep -v node_modules || echo "no conventional tooling"
```

- With `commitlint` + Husky `commit-msg`, commits MUST be conventional.
- With `release-please`, the PR-title type drives the version bump.
- With branch protection, use a feature/`hotfix/*` branch and a separate
  approving review.
- With none, follow the repo's own commit style; title per org convention.
