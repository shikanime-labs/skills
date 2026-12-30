# Cloud-pi-native Issue Conventions

Load when working in the cloud-pi-native/console repository — these override
the shikanime org defaults (English-only, shikanime templates) while the
generic procedure in SKILL.md still applies.

- Default repo / tracker: `cloud-pi-native/console` — run and link all issue
  queries against it directly.
- Artifact language is **French**. Common org rules: `sks-harness` →
  `references/cloud-pi-native.md`.
- Titles are template-shaped and the label is seeded by the template:
  bug → `🐛 [BUG] - <résumé>` with `--label bug`; feature →
  `💡 [REQUEST] - <résumé>` with `--label enhancement`. Keep the label the
  template set; do not strip it.
- Body = problem statement + « Définition du fini » ledger (`- [ ]`,
  command-decidable, verified N of N before the deliberate
  `gh issue close <N> -c "<evidence>"`) + a Références section. Mirror the
  ledger as in-session `todo` items — `todo` is the working copy, the issue
  is the record. Several PRs may resolve one issue together; the link stays
  `Issues liées` / `Refs`, one ledger per issue.
- PR link convention: `Issues liées: #N`; the PR body restates the linked
  commit. Console PRs are frequently mis-linked: verify the linked issue
  actually describes the change — if it does not, the rationale is
  unrecorded; say so instead of assuming it explains the change.

## French templates

### Bug issue

```bash
gh issue create \
  --repo cloud-pi-native/console \
  --title "🐛 [BUG] - <short summary>" \
  --label "bug" \
  --body "$(cat <<'EOF'
## Description

<explicit description of the incident>

## Etapes de reproduction

1. Aller à '...'
2. Cliquer sur '....'
3. Voir l'erreur

## Captures d'écran

## Logs

## Navigateurs

## OS

## Version de la console impactée

## Définition du fini

- [ ] Le correctif est terminé
- [ ] Les tests liés à ce correctif ont été ajoutés
EOF
)"
```

### Feature issue

```bash
gh issue create \
  --repo cloud-pi-native/console \
  --title "💡 [REQUEST] - <short summary>" \
  --label "enhancement" \
  --body "$(cat <<'EOF'
## Description

<brief feature explanation>

## PRs liées

## Issues liées

## Exemples simples

## Spécifications techniques

## Définition du fini

- [ ] La fonctionnalité est terminée
- [ ] Les tests liés à cette fonctionnalité ont été ajoutés
- [ ] La documentation liée a été ajoutée
EOF
)"
```

Author bodies as free text: natural paragraphs, no column wrapping, never
`nix fmt` / `mdformat` over an issue body.

## Regression rationale trace

Console commits frequently ship behavior changes with only a
`Signed-off-by` + `Change-Id` and no prose "why". To explain _why_ the code
behaves a certain way, trace the change instead of guessing:

1. Pickaxe: `git log --oneline -- <path>` — the commits touching the path.
2. Annotate the exact line: `git blame <file>` (or `-L <line>,<line>`).
3. Show the commit: `git show <commit>` — the message often omits the
   rationale.
4. Find the PR:
   `gh pr list --repo cloud-pi-native/console --search "<hash>" --state all`
   (or `gh search prs --repo cloud-pi-native/console "<title fragment>"`).
5. Follow the linked issue (`Issues liées: #XXXX` in the PR body) and verify
   it describes the change — see the mis-link caveat above.

## Refining an issue

Load when refining an issue in the cloud-pi-native/console repository — the
generic loop in SKILL.md is unchanged; these are the org overrides.

- Artifact language is **French only** — comments and convergence summaries.
  Common org rules: `sks-harness` → `references/cloud-pi-native.md`.
- Run every `gh` command against `--repo cloud-pi-native/console`.
- `research` fan-out: one `delegate_task` child per independent fact — never
  bundle several questions into a single `goal`. Isolate each child on a
  `research/<name>` branch (via `sks-task`) when the repo is touched;
  read-only, post only the conclusion as a comment, never edit product code.
- Suggested fan-out shape (French):

```python
delegate_task(
    tasks=[
        {
            "goal": "Rechercher <fait> : source autoritative pour <question>. "
            "Read-only ; poster la conclusion en commentaire (pas de "
            "trouvaille ni de liste de Références) ; n'éditer aucun code.",
            "context": "Issue <N> dans cloud-pi-native/console ; "
            "isole sur branche "
            "research/<name> si dépôt touché.",
            "toolsets": ["web", "terminal"],
        },
    ]
)
```

- Routing: open with `sks-issue`, RFC surface `references/discussion.md` (before
  the problem is statable), solver `sks-pr` (links back via `Refs:`), metadata
  via `sks-triage` once converged.

## Discussions

Load when working in a cloud-pi-native org repo.

### Org identity

- Target repo: `cloud-pi-native/console` — **Issues disabled, Discussions
  active** (the inverse of the shikanime layout); GraphQL examples use
  `repository(owner: "cloud-pi-native", name: "console")`.
- Artifact language: **français** — discussion bodies, sections, and comments
  follow the French house structure (`## Contexte`, open-question sections,
  `## PR liée` with a `#NNNN` link, not a raw URL).
- Categories: `General` (défaut pour une ouverture), `Ideas`.
- Links: full URL or `owner/repo#N` for cross-repo refs; bare `#N` links only
  within console.
- A discussion is an **ouverture** (contexte + questions ouvertes), never
  « Décision attendue » / « Définition du fini » (issue scope); lifecycle
  discussion → issue → issue comments → PR.

### Org-level surface

- `cloud-pi-native/.github` has `has_discussions: false` — unlike the
  shikanime org, there is **no org-level RFC
  surface** here. Cross-repo / org-level topics go to `console`
  Discussions, `General` category; never propose `.github` as a
  discussion surface in this org.
