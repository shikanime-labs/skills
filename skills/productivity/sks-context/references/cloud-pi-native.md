# Cloud-pi-native Org Environment Facts

Environment facts for running the workflow family in cloud-pi-native repos
(loaded by `sks-context` when operating in cloud-pi-native repos):

- Org identity: `cloud-pi-native`; default repo `console`. Artifact language
  for user-facing text (issues, discussions, PRs) is French; commits are
  English.
- Effective permissions: `yorha-operator` holds `pull` only on cpn repos —
  `.permissions.triage: false` and `.permissions.push: false` (probed
  2026-12-09 on `console` and `.github`). No push, no issue-metadata
  writes; milestone creation returns 404 without the triage right (reported
  during the console#3203 template migration). PRs are authored under
  `shikanime`; metadata writes go to a human with triage.
- Org issue fields: `orgs/cloud-pi-native/issue-fields` returns 404 — a
  valid "absent for this viewer" state, not a parse error. The REST
  endpoint 404s for non-admin members even where fields exist; known
  field ids live in `sks-triage` → `references/cloud-pi-native.md`.
- Org projects: `gh project list` returns nothing under this token. The
  `Socle` board (project 2) exists but board state is identity-scoped —
  card existence and Status read only under `shikanime` (`sks-dev` →
  `references/cloud-pi-native.md`).
- Discussions: `cloud-pi-native/.github` has `has_discussions: false` —
  no org-level RFC surface; RFCs live in `console` Discussions
  (General / Ideas, `sks-discussion` → `references/cloud-pi-native.md`).
- shikanime-labs mirrors (e.g. `cloud-pi-native-console`) are a separate
  case — probe per repo, never infer rights from the org
  (`sks-triage` → `references/write-permissions.md`).
