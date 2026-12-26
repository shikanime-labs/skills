# Shikanime Sweep Specifics

Common org rules: `sks-harness` → `references/shikanime.md`.

## Branches to keep

Never delete the default branch, protected branches, `release/*` tags, or
ghstack role branches of open stacks; confirm a branch has no open PR first
(`gh pr list --head <branch>`).

## Sweep scope

- The daily cleanup cron covers `shikanime-labs`, `shikanime-studio`, and
  `cloud-pi-native`.
- `cloud-pi-native` is pull-only for yorha-operator (not even an org
  member; `permissions.push=false` spot-checked) — the remote-branch sweep
  is stranded there; report, never retry per-repo.
- Archived repos (`.archived=true`) are push=false and out of scope.
