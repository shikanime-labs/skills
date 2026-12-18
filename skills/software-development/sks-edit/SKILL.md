---
name: sks-edit
description:
  "Use when a write-phase change needs authoring conventions: match edited
  files to a topic in the index and load its reference (TypeScript, Nix,
  secrets, manifests, prose, GitHub text, skills)."
version: 0.6.5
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
      - sks-dev
platforms:
  - linux
  - macos
  - windows
---

# Authoring Umbrella

`sks-edit` is a knowledge-base skill: this body carries the routing
index, and each authoring surface lives in one topic file under
`references/`. Match the files being edited to the table below, load
the matched topic file, and apply its rules. If several rows match,
prefer the most specific.

Verify a topic per `sks-review` `references/toolchain.md` (rumdl +
eval-schema/pointer checks); run it before shipping a topic change.

## Identify the authoring topic (match table)

| File / trigger | Topic file |
| --- | --- |
| `.ts` / `.tsx` under `apps/` or a shared package | `references/ts.md` |
| `.nix` in a flake / module / devshell | `references/nix.md` |
| New skill / profile under `skills/` | `references/skill.md` |
| `.py` under `skills/` — a script or an eval runner | `references/skill.md` |
| `secrets/*.enc.*`, `*.enc.env`, `*.enc.conf` | `references/sops-secrets.md` |
| Kubernetes manifests, `kustomization.yaml`, overlays, `Deployment` / `STS` | `references/kubernetes-manifests.md` |
| Docs, runbooks, commit / PR / issue body (STE prose), error messages | `references/text.md` |
| GitHub issue / PR / comment body, review threads | `references/github-text.md` |
| Markdown files in `skills/`, `docs/`, READMEs (80-column wrap, no parentheses, `per`/`see` cross-references) | `references/markdown-prose.md` |

Do not double-apply: if a `.nix` module emits YAML (`sopsFile`,
`secretGenerator`), it is Nix-only — the generated YAML belongs to the
Kubernetes manifests topic (`references/kubernetes-manifests.md`), not a second
edit. If a secret file is consumed by a Nix `sopsFile`, the Nix side uses
`references/nix.md` and the secret edit uses `references/sops-secrets.md` — two
distinct files, two distinct topics. One markdown file takes two layers, not two
topics: `references/markdown-prose.md` owns the mechanics (wrap, parentheses,
cross-reference shorthand) and `references/text.md` owns the sentence content.

## Shared references

The comment bar, prose caps, org map, and family entry points all live in
the prose topic: `references/text.md`. Topic files point at them from there.

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. The mapping file `sks-context` routes to for the harness in
  use carries the concrete primitives (execution ledger, board,
  delegation, scheduler, operator surface).
`sks-dev` (dev loop write phase), `sks-commit`, `sks-pr`, `sks-context`.

## Verification

No standalone command: each topic file carries its own verification
block; this skill only routes to it.

## evals routing

`evals/evals.json` carries five evals: three identification-routing matches
(two trigger phrasings plus one variant), one no-double-apply edge case, and
one anatomy check. Run with the repository's eval harness; assertions check
scope routing, not trivia.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-context` for the ledger toolset of the harness in use.
`sks-task` routes the task notion.
