# Shikanime Org Conventions

Org map for the `skills/software-development/` authoring skills, shared via
this base skill (`sks-edit-text`) when operating in a shikanime org repo.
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
| TypeScript | `sks-edit-ts` | console TS surface: `sks-edit-ts` references/cloud-pi-native-console.md |
| Nix | `sks-edit-nix` | fleet shapes: `sks-edit-nix` references/repo-shapes.md |
| Skill creation | `sks-edit-skill` | — |
| sops secrets | `sks-edit-sops-secrets` | Flux manifests: `sks-edit-sops-secrets` references/sops-manifests.md |
| Kubernetes manifests | `sks-edit-kubernetes-manifests` | live cross-check: `sks-edit-kubernetes-manifests` references/live-cross-check.md |
| Plain English | `sks-edit-text` | — |
| GitHub text | `sks-edit-github-text` | fallback shapes: `sks-edit-github-text` references/fallback-templates.md |

Load this file when a write-phase change touches a shikanime org repo and you
need the concrete repo names, paths, or the family-to-skill routing.

- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.
