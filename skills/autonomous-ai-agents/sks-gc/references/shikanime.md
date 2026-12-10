# Shikanime Org Conventions

Canonical checkouts live at `~/Source/Repos/github.com/<org>/<repo>` — run GC
from that repo root. Skill-created workspaces are siblings of it
(`../<repo>.<unit>`, `../<repo>.fix`), never subdirectories.

Remote-branch sweep orgs: `shikanime-labs` and `shikanime-studio`. Never
delete the default branch, protected branches, `release/*` tags, or ghstack
role branches of open stacks; confirm the branch has no open PR first
(`gh pr list --head <branch>`).

- Working doctrine: see `sks-context` `references/org-scope.md`.
