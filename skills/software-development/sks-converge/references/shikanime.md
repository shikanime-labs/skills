# Shikanime Org Conventions

Restack and conflict/divergence convergence; shikanime-org specifics:

- The org remote split (ssh `git@github.com:shikanime-labs/<repo>.git` vs the
  https gh remote) and protected-main landing rules: `sks-dev`.
- Org repos are cloned under `~/Source/Repos/github.com/<org>/<repo>`; jj
  workspaces for a repo sit next to it as siblings
  (`<repo>.<workspace>`).
- Push signing behavior used on this host: `--config signing.behavior=drop
  --config git.sign-on-push=false` (GitHub squash-merge re-signs
  server-side).
- Working doctrine: see `sks-context` `references/org-scope.md`.
