# Shikanime Org Conventions

Canonical checkouts live at `~/Source/Repos/github.com/<org>/<repo>` — run GC
from that repo root. Skill-created workspaces are siblings of it
such as `../<repo>.<unit>` or `../<repo>.fix`, never subdirectories.

Remote-branch sweep orgs: `shikanime-labs` and `shikanime-studio`. Never
delete the default branch, protected branches, `release/*` tags, or ghstack
role branches of open stacks; `git`-based org repos such as manifests
and skills may
enforce gitlint — irrelevant to deletion, but confirm the branch has no open
PR first (`gh pr list --head <branch>`).

- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.

## Sweep scope

- The daily cleanup cron covers `shikanime-labs`, `shikanime-studio`, and
  `cloud-pi-native`.
- `cloud-pi-native` is pull-only for yorha-operator (not even an org
  member; `permissions.push=false` spot-checked) — the remote-branch sweep
  is stranded there; report, never retry per-repo.

## Remote-branch sweep access

`cloud-pi-native` is pull-only for `yorha-operator` (not an org member;
`permissions.push=false` spot-checked): report-only, never retry per-repo.
Archived repos (`.archived=true`) are push=false and out of scope.
