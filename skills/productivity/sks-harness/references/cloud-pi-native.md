# Cloud-pi-native Org Conventions

The one common rules file for work in cloud-pi-native repos. Every skill
reads it for the facts below; a skill's own `references/cloud-pi-native.md`
holds only what is specific to that skill, and wins where the two differ.
Add a rule here when a second skill needs it, never as a copy.

## Scope and language

- Org `cloud-pi-native`; default repo and tracker `cloud-pi-native/console`,
  checked out at `~/Source/Repos/github.com/cloud-pi-native/console` with
  worktrees as siblings (`../console.<unit>`).
- User-facing text (issues, discussions, PRs, review comments) is
  **French**; commits are **English**. Repo values (labels, milestones,
  field options) stay as stored. Never import the shikanime templates or
  their headings.

## Commits and pull requests

- Commits are conventional (commitlint through Husky on `console`),
  SSH-signed, and carry the Automata co-author trailer: `sks-commit` →
  `references/cloud-pi-native.md`.
- Push to `origin` only, base `main`, with the bare `--head <branch>`: the
  `<org>:` prefix is only for a branch that lives in a fork.
- Fan-out work opens **draft** PRs.
- Link with `Issues liées: #N` / `Refs #N`, not `Related:`, and never a
  closing keyword: close deliberately once the ledger is verified N of N.
- Request no reviewer at opening: CODEOWNERS assigns; `sks-triage` fills
  only when none is set.
- Quality gate: SonarQube Code Analysis with 0 new issues, read via
  `gh pr checks`; Husky `pre-push` runs `vitest`.

## Permissions and boards

- Effective permissions: `yorha-operator` holds `pull` only on cpn repos —
  `.permissions.triage: false` and `.permissions.push: false`.
  No push, no issue-metadata
  writes; milestone creation returns 404 without the triage right (reported
  during the console#3203 template migration). PRs are authored under
  `shikanime`; metadata writes go to a human with triage.
- Org issue fields: `orgs/cloud-pi-native/issue-fields` returns 404 — a
  valid "absent for this viewer" state, not a parse error. The REST
  endpoint 404s for non-admin members even where fields exist; known
  field ids live in `sks-triage` → `references/issue-fields.md`.
- Work is tracked on the org-owned `Socle` board (project 2). Its state is
  identity-scoped: `gh project list` returns nothing under `yorha-operator`,
  and cards read and write only under `shikanime`. Mechanics:
  `sks-project` → `references/cloud-pi-native.md`.
- Discussions: `cloud-pi-native/.github` has `has_discussions: false` —
  no org-level RFC surface; RFCs live in `console` Discussions
  (General / Ideas, `sks-discussion` → `references/cloud-pi-native.md`).
- shikanime-labs mirrors (e.g. `cloud-pi-native-console`) are a separate
  case — probe per repo, never infer rights from the org
  (`sks-triage` → `references/write-permissions.md`).
