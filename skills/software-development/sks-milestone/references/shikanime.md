# Shikanime Org Conventions

## Nixpkgs-release plane

One milestone per nixpkgs release, titled after the release (`26.11`), due
on its ship date, present on every Nix repo the orgs ship. Items that move a
repo's nixpkgs baseline (flake.lock bumps, module fixes for the new release)
land on the current release milestone; drift is auditable per repo. The
release calendar lives in `references/nixpkgs-calendar.md`; the cadence is
the nixpkgs cadence — two releases a year, no patch granulation.

Eligibility for assignment: the item's diff moves `flake.lock`, touches
nixpkgs-derived packages or modules, or explicitly targets the release.

### Roster test

A repo ships Nix iff it roots a `flake.nix`; archived repos drop out at the
list step. Probe with `repos/<org>/<repo>/contents/flake.nix` in the
Procedure 1 roster loop. Org `.github` repos count when they carry Renovate
configs, even where they do not root a flake.

Target orgs — `ORGS="shikanime-labs shikanime-studio shikanime-x"` — all
three take the same release milestones, aligned to the one nixpkgs calendar.

### Roster snapshot

Nix repos (root a `flake.nix`, non-archived; verified by live scan — GitHub
repo list ∩ `flake.nix` probe):

- `shikanime-labs`: .github, actions, algorithm, colemak, cpin-operator,
  curriculum-vitae, dashboards, devlib, dotfiles, enhancements, identities,
  knix, machines, manifests, minishells, skills, tailnet, wharf, xqbit
- `shikanime-studio`: .github, hakurei, tailscale-gateway, websites
- `shikanime-x`: curriculum-vitae, enhancements

Re-verify with the discovery step before any batch; when the live scan
disagrees, the scan wins and this snapshot is updated in the same unit.

## Placement rules

- Milestones live on each repo (per-repo GitHub milestones), never on a
  board; the board plane (`sks-project`) tracks cards, this plane tracks
  releases.
- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.
