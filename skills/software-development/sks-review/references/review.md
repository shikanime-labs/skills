# Review Doctrine (Independent Verdict)

The reviewer never verifies its own work. Two layers, both fail-closed:

1. **Self-review checklist** (the agent that wrote the diff) — a fast pre-scan
   before an independent pass. Caught issues are fixed by the author, not the
   reviewer.
2. **Independent reviewer subagent** — a delegation child (`delegate_task` on
   Hermes; harness mapping: `sks-task/references/fan-out.md`)
   with ONLY the pass-1 bundle: diff + scan results + caller/test map. No other
   shared context. Returns JSON;
   unparseable = FAIL.

## Same-model blind spots

When the same model wrote the diff and reviews it, the self-review
carries the assumptions that produced the bug — a same-model pass
saying "looks correct" is not verification. The independent pass and
the deterministic gates (tests, build, scan) are the check, and they
matter most on diffs that fix a previously reported bug
(`references/regression-patterns.md`).

## Self-review checklist

- [ ] No hard-coded secrets, API keys, credentials (see `security-scan.md`)
- [ ] Input validation at trust boundaries
- [ ] SQL/queries parameterized; no f-string/`.format` interpolation
- [ ] File ops validate paths (no traversal)
- [ ] External calls have error handling (I/O, network, DB)
- [ ] No leftover debug `print`/`console.log`
- [ ] No commented-out code
- [ ] Tests live with the owning unit (config in config specs, transport in
      client specs, domain in service specs); names describe behavior/ownership
- [ ] No AI-marker comments; commit/license/Nix/Go conventions honored
- [ ] Auth/JWT bound to client+audience; JWKS has timeout + cache strategy

## Independent reviewer contract

Dispatch with the diff inline and the static-scan results. Fail-closed rules:

- `security_concerns` non-empty -> `passed` must be false
- `logic_errors` non-empty -> `passed` must be false
- diff unparseable -> `passed` must be false
- only `passed=true` when BOTH lists empty

```json
{
  "passed": true,
  "security_concerns": [],
  "logic_errors": [],
  "suggestions": [],
  "summary": "one-sentence verdict"
}
```

SECURITY (auto-FAIL): hard-coded secrets, backdoors, data exfiltration, shell
injection, SQL injection, path traversal, `eval()`/`exec()` on user input,
`pickle.loads()`, obfuscated commands.

LOGIC ERRORS (auto-FAIL): wrong conditional, missing error handling for
I/O/network/DB, off-by-one, race conditions, code contradicts intent.

SUGGESTIONS (non-blocking): missing tests, style, performance, naming.

## Dual review for contested verdicts

One independent reviewer can still share a blind spot with the author.
When a verdict gates a high-risk landing — an unattended review, a
security-relevant diff, or a contested verdict — dispatch two
independent reviewers with the identical rubric and no shared context
(neither sees the other's output):

- Both must pass. One reviewer catching an issue is enough to fail —
  the other's blind spot is exactly the failure mode this exists to
  break.
- Merge the two findings and dedupe to one anchor per issue.
- Each round uses fresh reviewers: prior-round context anchors them.
- Cap the fix-and-re-review cycles at three; past the cap, escalate to
  the human instead of looping.

## Verdict mapping

`passed` + no blocking -> the human approves. Any blocking -> `REQUEST_CHANGES`.
The agent posts the review; it never clicks approve/merge on its own authority
beyond what `sks-converge` permits.

## Modèles de Revue

Pour les dépôts dont les artefacts de review sont en français. Pas de `(...)`
dans les titres. Chaque constat est posté en commentaire inline sur SA ligne
(revue unique via l'API), pas en un seul gros commentaire. Voir
`references/inline-comments.md` pour les commandes `gh api`.

### Corps de la revue (2-3 phrases max + éloge)

```markdown
**Verdict :** Changements demandés | Approuvé | Commentaire

<2-3 phrases : synthèse du changement, son effet sur la santé du code, et un
point positif précis (pourquoi c'est bien).>
```

### Commentaire inline (un par constat, sur sa ligne)

```markdown
[🔴 Bloquant] <problème>. Suggestion : <correctif>. [🟠 Important] <problème>.
[🟡 Nit] <préférence de style>. [⚪ Suggestion] <amélioration optionnelle>. [✨
Éloge] <bonne pratique — pourquoi.>
```

### Message de commit suggéré (si commitlint rejette)

```markdown
Message de commit suggéré :

    fix(<scope>): <description impérative, minuscule, <= 72 car>

    <corps optionnel : pourquoi, pas quoi>
```

L'auteur amende sa branche (`git commit --amend` / rebase) ; le réviseur ne pousse
jamais.

```markdown
## Revue de code — <titre court>

**Verdict :** Changements demandés | Approuvé | Commentaire

### 🔴 Bloquant (à corriger avant fusion)

- **<chemin:fichié:ligne>** — <problème>. Suggestion : <correctif>.

### 🟠 Important

- **<chemin:fichié:ligne>** — <problème>.

### 🟡 Nit (style)

- **<chemin:fichié:ligne>** — <préférence de style>.

### ⚪ Suggestion

- **<chemin:fichié:ligne>** — <amélioration optionnelle>.

### 📚 Note pédagogique

- <point de connaissances pour l'auteur>.

### ✨ Points positifs

- <ce qui est bien fait>.

### Vérifications effectuées

- [ ] Branche depuis `origin`
- [ ] Auteur : identité de l'org (cf. conventions d'org)
- [ ] `pnpm test` (vitest) vert
- [ ] Conventions : commits conventionnels, pas de commentaire marqueur IA
- [ ] Contrats `@ts-rest` synchronisés client/serveur
- [ ] Schéma Prisma + migration cohérents
- [ ] Pas de secret dans le diff (`.env` ignoré)
- [ ] SonarQube Quality Gate passed (`gh pr checks <N>` — 0 new issues)
```

### Règles de ton

- Questions plutôt que commandes ; suggestions plutôt que mandates.
- Séparer ce que les linters/CI attrapent de ce que la revue humaine doit voir.
- En cas de doute (PR draft) : `--comment` plutôt que `--request-changes`.

### Publication du verdict

```bash
# Changements demandés
gh pr review <N> --request-changes --body "Voir commentaire ci-dessus."
# Approuvé
gh pr review <N> --approve --body "Revue OK, pas de point bloquant."
# Commentaire simple
gh pr review <N> --comment --body "Quelques suggestions non bloquantes."
```

## Console Review Procedure Detail (Phases 2 & 3)

Cloud-pi-native console checkpoints. Load when reviewing a console PR; see
`references/cloud-pi-native.md` for the full org rules.

### Phase 2 — High-level architecture checklist

Run against `references/console-architecture.md`:

- resource 3-file pattern
- hook lifecycle
- plugin module augmentation
- Prisma multi-file schema
- env override chain
- NestJS conditional enablement

Flag any deviation from these patterns.

### Phase 3 — Line-by-line checklist

- Strict TS
- vue-dsfr usage
- BigInt permission bitmasks
- `@ts-rest` contract changes (stay in `packages/shared`, keep client/server in
  sync)
- secret hygiene (`.env` gitignored)
- no AI-marker comments
- conventional commit prefixes: `feat|fix|chore|docs|refactor|revert|build`

Per-area pitfalls: see `references/console-architecture.md` and
`references/pitfalls.md`.
