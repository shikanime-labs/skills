---
name: sks-edit
description:
  "Use when a write-phase change needs authoring conventions: match the files
  being edited to a `sks-edit-<subject>` skill in the table below and load it."
version: 0.3.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - editing
      - authoring
      - conventions
      - identification
    related_skills:
      - sks-edit-ts
      - sks-edit-nix
      - sks-edit-text
      - sks-edit-github-text
      - sks-edit-skill
      - sks-edit-sops-secrets
      - sks-edit-kubernetes-manifests
      - sks-dev
platforms:
  - linux
  - macos
  - windows
---

# Authoring Umbrella

`sks-edit` routes a write-phase change (see `sks-dev`) to the matching
authoring skill under `skills/software-development/`. Match the files being
edited to the table below, load the matched `sks-edit-<subject>` skill, and
apply its rules. If several rows match, prefer the most specific.

## Identify the authoring skill (match table)

| File / trigger | Skill |
| --- | --- |
| `.ts` / `.tsx` under `apps/` or a shared package | `sks-edit-ts` |
| `.nix` in a flake / module / devshell | `sks-edit-nix` |
| New skill / profile under `skills/` | `sks-edit-skill` |
| `secrets/*.enc.*`, `*.enc.env`, `*.enc.conf` | `sks-edit-sops-secrets` |
| Kubernetes manifests, `kustomization.yaml`, overlays, `Deployment` / `STS` | `sks-edit-kubernetes-manifests` |
| Docs, runbooks, commit / PR / issue body (STE prose), error messages | `sks-edit-text` |
| GitHub issue / PR / comment body, review threads | `sks-edit-github-text` |

Do not double-apply: if a `.nix` module emits YAML (`sopsFile`,
`secretGenerator`), it is Nix-only — the generated YAML is
`sks-edit-kubernetes-manifests`'s surface, not a second edit. If a secret
file is consumed by a Nix `sopsFile`, the Nix side uses `sks-edit-nix` and
the secret edit uses `sks-edit-sops-secrets` — two distinct files, two
distinct skills.

## Shared references

The comment policy (comment bar, prose caps) and the shikanime org map live
in the base skill `sks-edit-text` — siblings point at them as
`sks-edit-text` references/comment-policy.md and
`sks-edit-text` references/shikanime.md.

## See also

`sks-dev` (dev loop write phase), `sks-commit`, `sks-pr`, `sks-context`.

## Verification

No standalone command: each `sks-edit-<subject>` skill carries its own
verification block; this skill only routes to it.

## evals routing

`evals/evals_test.json` carries three prompts grading identification routing (two
trigger phrasings + one no-double-apply edge case). Run with the repository's
eval harness; assertions check scope routing, not trivia.
