# Shikanime Org Conventions

Org map for the `skills/software-development/` authoring skills, shared via
this base skill (`sks-edit`) when operating in a shikanime org repo.
Concrete repos live at `~/Source/Repos/github.com/shikanime-labs/<repo>` (see
`sks-context` for the ecosystem map).

## Commit conventions

Commits carry the org co-author trailer
`Co-authored-by: Automata <automata@shikanime.studio>` (`sks-commit`).

## Paths

- Fleet-config repo: `shikanime-labs/machines`
- Render repo: `shikanime-labs/manifests`
- All org checkouts: `~/Source/Repos/github.com/shikanime-labs/<repo>`

## Family entry points under `skills/software-development/`

| Family | Skill | Extra reference |
| --- | --- | --- |
| TypeScript | `sks-edit` | console TS surface: `sks-edit` references/ts/cloud-pi-native-console.md |
| Nix | `sks-edit` | fleet shapes: `sks-edit` references/nix/repo-shapes.md |
| Skill creation | `sks-edit` | — |
| sops secrets | `sks-edit` | Flux manifests: `sks-edit` references/sops-secrets/sops-manifests.md |
| Kubernetes manifests | `sks-edit` | live cross-check: `sks-edit` references/kubernetes-manifests/live-cross-check.md |
| Plain English | `sks-edit` | — |
| GitHub text | `sks-edit` | fallback shapes: `sks-edit` references/github-text/fallback-templates.md |

Load this file when a write-phase change touches a shikanime org repo and you
need the concrete repo names, paths, or the family-to-skill routing.

- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.
