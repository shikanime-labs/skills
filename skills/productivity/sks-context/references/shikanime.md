# Shikanime Org Environment Facts

Environment facts for running the workflow family in shikanime repos
(loaded by `sks-context` when operating in shikanime repos):

- Org identity: `shikanime-labs`, `shikanime-studio` and `shikanime-x`
  GitHub orgs.
- Repo paths: `~/Source/Repos/github.com/<org>/<repo>`; dual-clone
  discipline with the `.hermes/skills` mirror.
- Remote split: local path may say `shikanime-labs` while the gh remote is
  `shikanime-studio` (nix-containers) — the gh remote is canonical.
- Protected-main repos (land via PR only): `shikanime-labs/actions`.
  Rulesets-backed repos (e.g. `manifests`) read as unprotected via the
  classic endpoint — detect via rulesets.
- Commit trailers: repo-mandated `Signed-off-by` (gitlint CC1 on
  `manifests` and `skills`); the Automata co-author rides by default per
  `sks-commit`.
- Push policy: working branches to `origin`; direct push to `main` only on
  explicit user authorization; landing is `gh pr merge --squash` in
  dependency order (see `sks-land`).
- Toolchain: jj + `gh` (no bare git remote inside jj isolation workspaces —
  pass `-R <org>/<repo>`); `nix` for NixOS-class repos.
- The checkouts are a read-only REFERENCE surface and routinely lag
  `origin` by dozens to hundreds of commits (jj workspaces also hold stale
  side branches). A grep over the working copy answers "what was true when
  this clone was last touched", not "what remains": fetch first and measure
  residue against `origin/main` — `git fetch origin && git grep -n
  '<pattern>' origin/main -- <paths>` (inside a jj isolation workspace
  without git remotes, run it from the repo's main checkout instead) —
  before declaring any reference remaining, or the plan re-cuts units for
  work another session already landed. Cross-check every "still present"
  hit against the merged PR that claims to have removed it
  (`gh pr list -R <org>/<repo> --state merged --search '<topic>'` — in a
  jj workspace pass `-R` or gh cannot select the repository).

Scope, artifact language, and working doctrine shared across surfaces:
`references/org-scope.md`.
