# Shikanime Pull Request Specifics

Common org rules: `sks-harness` → `references/shikanime.md`.

- CODEOWNERS is `* @shikanime-labs/core` on `skills`, which is what requests
  the reviewers.
- Repo-enforced PR body shape: the org's `manifests` repo requires
  `Related:` + `Signed-off-by` via its `AGENTS` file — follow the repo.
- Org PR template: `shikanime-labs/.github` at
  `.github/PULL_REQUEST_TEMPLATE.md` — headings `# Why` / `## What` /
  `## Verification` / `## References`, `Related:` full issue URL. No
  repo-level templates exist (manifests/tailscale-gateway/devlib checked);
  this template wins over the fallback shape for every labs
  repo.
