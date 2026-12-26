# Shikanime Development Specifics

Common org rules: `sks-harness` → `references/shikanime.md`.

- NixOS/infra repo examples: `machines`, `nix-containers`; fleet practice
  is `nix eval`/`nix build` gates before switch and a control-plane quorum
  requirement.
- A manifests-class repo's `AGENTS.md` carries the `Related:` URL
  convention (body, Repo class detection).
- Gitlint envelope in full: `references/git-commit-pitfalls.md`.
