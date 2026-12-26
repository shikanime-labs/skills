---
name: sks-edit
description: >-
  Use when a write-phase change needs authoring conventions: match edited files
  to a topic in the index and load its reference (TypeScript, Nix, secrets,
  manifests, prose, GitHub text, skills).
version: 0.7.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: transient
    depends_on: []
  hermes:
    tags:
      - editing
      - authoring
      - conventions
      - identification
    related_skills:
      - sks-dev
      - sks-commit
      - sks-harness
      - sks-pr
      - sks-review
      - sks-task
platforms:
  - linux
  - macos
  - windows
---

# Authoring Umbrella

`sks-edit` is a knowledge-base skill: this body carries the routing
index and the cross-topic discipline, and each authoring surface lives
in one topic file under `references/`. Match the files being edited to
the table below, load the matched topic file, and apply its rules. If
several rows match, prefer the most specific.

Verify a topic per `references/toolchain.md` (rumdl +
eval-schema/pointer checks); run it before shipping a topic change.

## When to Use

Transient: the skill that writes the file loads it. A user asks for the
change, not for this skill.

- A write phase reaches a file or a text body the match table lists.
- A sibling skill names a topic file here, as `sks-commit` does for prose.
- "How do we write X here?" for code, manifests, secrets, docs, or skills.

Don't use for reviewing a finished diff (`sks-review`) or for the branch,
commit and landing steps around the edit (`sks-dev`).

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
| PR title, body, base, repo-class rules | `references/pr-conventions.md` |
| Markdown files in `skills/`, `docs/`, READMEs (80-column wrap, no parentheses, `per`/`see` cross-references) | `references/markdown-prose.md` |

Do not double-apply: if a `.nix` module emits YAML (`sopsFile`,
`secretGenerator`), it is Nix-only — the generated YAML belongs to the
Kubernetes manifests topic (`references/kubernetes-manifests.md`), not a second
edit. If a secret file is consumed by a Nix `sopsFile`, the Nix side uses
`references/nix.md` and the secret edit uses `references/sops-secrets.md` — two
distinct files, two distinct topics. One markdown file takes two layers, not two
topics: `references/markdown-prose.md` owns the mechanics (wrap, parentheses,
cross-reference shorthand) and `references/text.md` owns the sentence content.

## Authoring discipline

Each topic file in the table carries surface detail; these rules apply
to every topic, before and during an edit.

- **Force the facts before the first edit.** Self-evaluation does not
  work: asked "are you sure?", the answer is always yes. Before the
  first edit to a file, state the facts: every file that imports or
  calls it, searched in the tree rather than recalled; the public
  declarations the change touches; when the file reads or writes data,
  the field names, structure, and formats, with synthetic values, never
  production data; and the user's instruction, quoted verbatim. A new
  file names the call sites that will reach it and confirms no existing
  file serves the same purpose. A change that touches no public
  declaration and no data narrows to the call sites that rely on the
  changed behavior.
- **Inherit the codebase's conventions before editing it.** In a
  codebase you have not yet matched, scan for its implicit rules —
  declaration order, naming, error-handling style, where cross-cutting
  utilities live — and follow the dominant exemplar. A minority pattern
  does not propagate; a near-even split is resolved with the operator
  one question at a time, never mixed silently. Record the resolution
  as a checkable rule so the next edit inherits it.
- **Docs before memory.** When authoring against a framework or library
  API, fetch the current upstream documentation and match the pinned
  version before writing the call; prefer the official source. Bound
  the lookups, a few per question, then state the uncertainty instead
  of guessing an API shape.
- **The baseline floor, every topic.** Code is read more than it is
  written: names state intent, and simple beats clever — no
  speculative generality, no premature optimization. Default to
  immutable updates; mutate in place only where the codebase's exemplar
  does.
- **Failures are loud, every topic.** Every catch handles, rethrows, or
  logs — a swallowed failure is a defect. Expected failures belong in
  the return type, not the exception flow; retry only transient
  failures, and stop calling a dependency that keeps failing instead of
  queueing work against it. User-facing text carries no internal
  detail.

## Pitfalls

- **Editing from the index alone.** The table routes; the rules live in the
  topic file. An edit made after reading only this body misses all of them.
- **Doubling a topic.** Two topics on one surface apply conflicting rules.
  The exceptions are the ones the table's notes name.
- **Naming a sub-skill.** Topics were separate skills once. Point at
  `sks-edit` plus the topic file, never at `sks-edit-<subject>`.

## Shared references

The comment bar, prose caps, org map, and family entry points all live in
the prose topic: `references/text.md`. Topic files point at them from there.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-dev` — the loop whose write phase loads this skill.
- `sks-commit`, `sks-pr` — the surfaces the authored text ships on.
- `sks-review` — enforces the same conventions on the diff.
- `references/toolchain.md` — verifying a topic, grading a rewrite, and staging
  fixture evals.

## Verification

No standalone command: each topic file carries its own verification
block; this skill only routes to it.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
