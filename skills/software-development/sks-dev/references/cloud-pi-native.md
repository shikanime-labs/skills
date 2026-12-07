# cloud-pi-native Console Facts

## Contents

- [Org identity](#org-identity)
- [Board tracking](#board-tracking)
- [Checkout et layout](#checkout-et-layout)
- [Toolchain et commandes](#toolchain-et-commandes)
- [Deep recipes (load on demand, cloud-pi-native/console only)](#deep-recipes-load-on-demand-cloud-pi-nativeconsole-only)
- [Pitfalls (console-specific, load on demand)](#pitfalls-console-specific-load-on-demand)
- [cloud-pi-native-core Extraction Library](#cloud-pi-native-core-extraction-library)
Load when working in the cloud-pi-native/console repository.

## Org identity

- Default repo: `cloud-pi-native/console`. Artifact language (issues,
  discussions, PRs) is **French**; commits in English.
- Push to `origin` only; PRs with `--head cloud-pi-native:<branch>`
  (origin-only; the legacy fork-head guidance is retired).
- Commit author identity:
  `William Phetsinorath <william.phetsinorath-open@interieur.gouv.fr>`,
  SSH-signed; attribution trailer
  `Co-authored-by: Automata <automata@shikanime.studio>` always (see
  `sks-commit` → `references/cloud-pi-native.md`).
- Husky `pre-push` runs `vitest`: unit tests must pass before `jj git push`.
- PR↔issue linkage: `Refs #N` by default; never open a PR without an issue
  behind it. Linkage is many-to-many; after the final PR's merge, verify task
  N on N and close deliberately (`gh issue close <N> -c "<evidence>"`).
- Lifecycle: discussion → issue (French problem statement + `Définition du
  fini` ledger) → issue comments → PR. Discussion RFC first when the problem
  is unconverged.
- Multi-ticket chantiers: the dedicated « 🌈 Épic » issue form (added by
  console#3095) creates the epic; sub-tickets attach as native sub-issues,
  and the epic's « Références » section cites only non-sub-ticket context:
  the sub-issue tree is the source of truth for the work set.
  `[EPIC]`/`[BUG]` title prefixes on old issues are legacy; classification
  lives in labels.
- `yorha-operator` files issues but cannot open PRs on console (not a
  collaborator): author PRs under `shikanime` — attribution still comes
  from the commit (William author + Automata trailer), and the author /
  approver account split is what the approval rules expect.

## Board tracking

- Console cards live on the org-owned board "Socle" (project 2, owner
  `cloud-pi-native` — this org owns its own boards, unlike the shikanime
  owner-user convention). Status options: Backlog / To do / In progress /
  To review / Ready for test HP / Done. Status and Priority are per-card
  Projects V2 fields, never auto-filled at issue creation — set them
  explicitly (`gh project item-edit --id <itemID>`; there is no `--item-id`).
  Sprint boards: 13 Backlog-PI18,
  14 PI-18- exploit', 15 Exploit - PI18.
- The sidebar "Fields" (Priority, Effort) are org-level issue fields, a
  separate system from board fields; the REST org-fields endpoint 404s for
  non-admin org members, and nothing populates them on `gh issue create`.
  An empty sidebar Fields section is normal, not a sync failure.
- Board state is identity-scoped: under `yorha-operator`, project graphs,
  `issue.projectItems`, and project item nodes return NOT_FOUND or empty —
  silently, indistinguishable from real deletion. Read card existence and
  Status under `shikanime` only; write proofs live there too. Cheap
  single-node read-back: keep the item id from `gh project item-add`, query
  that node's `fieldValueByName(name:"Status")`, probe its `__typename`
  first (this gateway's type is `ProjectV2ItemFieldSingleSelectValue`; both
  standard inline-fragment names fail), then select on that.
- `gh project item-list` over the 2000+-item board burns enough of the
  hourly GraphQL budget that a same-hour verification listing trips the
  limiter; use the single-node path above instead of any bulk listing.

## Checkout et layout

- Checkout local : `~/Source/Repos/github.com/cloud-pi-native` ; dépôt
  `console` ; commandes lancées depuis `console/`.
- `console/README.md` — overview, architecture, ports, run modes.
- `console/CONTRIBUTING.md` — scope, backend target, quality gates.
- `console/package.json` — workspace scripts : lint, test, build, docker.
- `console/.github/PULL_REQUEST_TEMPLATE.md` — sections de PR requises.
- `console/apps/server-nestjs` — backend cible actuel ; `console/apps/server`
  — historique, **ne pas modifier** (frozen ; contributions rejetées, y
  compris bug fixes).
- `console/misc/plugins.md` — cycle de vie des plugins ;
  `console/playwright/README.md` — e2e Playwright.

## Toolchain et commandes

- Docker >= 27 (compose >= 2.35, buildx), Node.js >= 24, pnpm >= 10.
- Install/build/generate : `pnpm install`, `pnpm build`,
  `pnpm --filter @cpn-console/server-nestjs run db:generate`.
- Lancer : local+remote → `pnpm run dev` puis
  `pnpm --filter @cpn-console/server-nestjs run dev` +
  `pnpm --filter @cpn-console/client run dev` ; full containerisé →
  `pnpm run docker:dev` ; intégration → `pnpm run docker:integ` ou
  `pnpm run integ`.
- Checks avant soumission : `pnpm lint`, `pnpm test`, `pnpm playwright:test`
  si un parcours est touché.

## Deep recipes (load on demand, cloud-pi-native/console only)

- **Gates / module consistency / vitest+e2e+Playwright rules** — the issue is
  the gates file, CI is the runnable check, required checks + draft PRs are
  the wall, PR body restates N-of-N from live measurements; 3-file module
  split, all Prisma calls through `<module>-queries.utils.ts`, namespaced
  config injection, `@cpn-console/hooks` flags `'enabled'`/`'disabled'`,
  `mockDeep` + faker test factories, no describe-scope calls, e2e-spec for
  systemic reconciler changes (`describe.runIf(process.env.E2E)`),
  Playwright for user-facing+systemic (socle cahier fallback at
  `../documentation-interne-socle/Tests Fonctionnels/`).
- **Migration parity (apps/server → apps/server-nestjs)** — before approving
  cutover, grep emitted `eventEmitter.emitAsync('<entity>.<verb>')` vs
  `@OnEvent` consumers vs legacy `hook.<entity>` calls: an event with no
  `@OnEvent` → `capturePluginResult` bridge silently drops Keycloak/GitLab
  sync at cutover → REQUEST CHANGES. Also: event-in-transaction ordering is
  parity-preserving; dead imports added to `main.module.ts` are scaffolding;
  a live-vs-at-cutover severity must be stated.
- **jj/git snapshot desync** — raw git writes leave jj's snapshot stale:
  `touch` changed files to force re-snapshot; never trust `jj squash`'s
  "Nothing changed."; verify with `jj diff -r @`; recovery sequence +
  two-fixes-one-tree splitting in the full recipe (`git apply` → `touch` →
  `jj squash --into @ --config ui.editor=cat`).
- **Push a patch on a branch** — split unrelated edits FIRST and prove the
  split minimal before pushing: save WIP (`jj diff > /tmp/wip.patch`),
  `jj restore --from main --to @`, rebuild the fix by hand on `jj new main`,
  verify `jj diff -r <commit> --stat` is exactly the intended files, re-point
  the bookmark (`--allow-backwards` if ancestor), push origin, restore WIP.
  A 2-file fix once shipped as 7 files when the saved patch was applied
  blindly.

## Pitfalls (console-specific, load on demand)

- `apps/server` is frozen: contributions rejected, including bug fixes.
- **Unsalted SHA-256 token hash is REQUIRED**
  (`apps/server-nestjs/src/utils/crypto.ts` mirrors legacy `apps/server`) —
  a CodeQL `js/insufficient-password-hash` alert here is EXPECTED; do NOT
  migrate to bcrypt/argon2/scrypt (invalidates every shared token) without a
  coordinated two-server migration.
- GitHub bot comments (CodeQL / `github-code-quality[bot]`) anchor to the
  commit they ran on — re-read the file at HEAD before acting.
- `Closes #N`/`Fixes #N` auto-close fires before the `Définition du fini` is
  verified — close deliberately after N-sur-N.
- ArgoCD redeploy needs an image tag change; manifest-only changes may not
  rollout.
- `jj split` launches `hx` (hardcoded `ui.editor="hx"`); bypass:
  `jj split --config ui.editor=cat <paths>`.
- Move a PR bookmark: `jj bookmark move <name> -t <rev>`; push with
  `jj git push --bookmark <name>` (repeat `--bookmark` per bookmark; no
  `--allow-new` flag — it errors).
- Clean PR line off a polluted WC: `jj new <bookmark>` isolates your change.
- Content vs tracking conflict: a 2-sided `<<<<<<<` resolves in the WC; a
  `<name> (conflicted)` bookmark is a remote-tracking conflict on another
  branch — do NOT `jj bookmark set` it; confirm ancestry first
  (`jj log -r "::@" | grep <bookmark>`).
- `jj git push --deleted` sweeps ALL locally-deleted bookmarks; drop one via
  `jj bookmark delete <name>` + targeted push.
- GitLab 409 "Username has already been taken" is NORMAL (OIDC auto-provision
  collision) — don't build a handler; if the user says "X is normal, ignore
  it", drop the handling commit entirely rather than ship a no-op guard.
- Force-push to an EXISTING PR branch: `jj git push` lies when `@origin`
  tracking is stale; from the `console` workspace run
  `git push --force https://github.com/cloud-pi-native/console <SHA>:refs/heads/<branch>`
  (retry once on send-pack disconnect; other workspaces lack the loose
  object).
- `jj log -T 'commit_id'` returns graph glyphs — strip:
  `SHA=$(jj log -r <rev> -T commit_id | tr -d '○│~ ' | head -1)`; never pass
  `@` (empty WC) as the ref.
- No `as` TypeScript cast in NEW nestjs code (hard constraint):
  `as never`/`as any`/`as X` prohibited; prefer typing or
  `mockResolvedValueOnce` sequencing. Parameter annotations are not casts.
- Shared-file collision across a migration wave: defer, don't edit blindly —
  flag "shared with #X/#Y — coordinate at merge" in the PR body; only fix
  files unique to your PR.
- Patching an in-flight PR: read files at the PR BRANCH state (workspace
  pinned to the PR head), never at main — the branch may already carry
  reshaping (e.g. the contract already imports a `CreatePersonalAccessTokenBodySchema`
  that main lacks) and main-based analysis will misplace the edit.
- Trust jj/gh ground truth, not subagent self-reports — verify with
  `jj bookmark list` / `gh pr view <N> --json headRefOid` / `jj diff -r <rev>`
  before reporting done.
- `jj diff --stat` on a described WC compares against the REMOTE-TRACKING
  parent, not the old PR head — 5 "extra" files were byte-identical to the
  old head. Prove the delta with
  `jj diff --from <old-head-sha> --to <new-sha> --stat` before repairing.
- Make random generators deterministic via a `Crypto.prototype.getRandomValues`
  spy stub instead of extracting `mock.calls` for password-capture assertions
  (`array.fill(0)` → `'a'.repeat(n)`). Never `vi.mock` the module (blocks
  `import * as`, `importOriginal` generic fails under LSP) and never
  generator/DI/param threading — user rejected all three.
- Push 403 = wrong gh account: git's HTTPS helper uses the ACTIVE gh account
  (`gh auth switch --user <user>` first); `GH_ACCOUNT=` does not affect it.
  Locked switch: `sks-sudo`.
- Fresh jj workspace gates without devenv: `pnpm install --frozen-lockfile
  --ignore-scripts` inside the workspace works standalone (store hardlinks,
  seconds). Do NOT symlink the parent checkout's `node_modules` into the
  workspace — pnpm's `confirmModulesPurge` aborts non-TTY
  (`ERR_PNPM_ABORTED_REMOVE_MODULES_DIR_NO_TTY`). Build the dep chain before
  gating: `pnpm -C packages/logger build` precedes `packages/shared`, plus
  `packages/hooks`; then `pnpm -C apps/server-nestjs run db:generate`
  (postinstall is skipped by --ignore-scripts, so the first server build
  fails with hundreds of TS2305 'no exported member' errors until the
  Prisma client is generated), then `pnpm -C apps/server-nestjs build`
  (no type-check script; build IS the tsc gate) + scoped eslint
  (`eslint --fix` — perfectionist collation guesses fail by hand).

## cloud-pi-native-core Extraction Library

Load when working in `shikanime-labs/cloud-pi-native-core` (NOT the
cloud-pi-native/console repo — different org, different rules).

### Identity and conventions

- Checkout: `~/Source/Repos/github.com/shikanime-labs/cloud-pi-native-core`.
  Always edit in jj workspaces (`.domain`, `.topology`, `.renovate`, ...),
  never the cloned checkout (repo AGENTS.md mandates this).
- Artifact language: English. Commit envelope: plain capitalized title
  (no conventional-commit prefix), `Design:`/`Related:`/`Closes #` body
  labels, `Co-authored-by: Automata <automata@shikanime.studio>` plus
  `Signed-off-by: Shikanime Deva <william.phetsinorath@shikanime.studio>`
  (gitlint CC1 rejects its absence).
- Resource type strings: `Cpn.<Service>.<Resource>`, globally unique.
- Reconciler convention: observe → ensure → sync; one body converges from
  any starting point. "Trust observed state, never olds" concerns
  convergence, not prop-mutation guards — rejecting a slug change on
  `olds !== undefined` is the correct pattern when child names derive
  from the prop (delete only knows the latest slug).
- Alchemy version: `2.0.0-beta.81` (Effect-based). `reconcile` receives
  `{ id, fqn, instanceId, news, olds, output, session, bindings }`;
  `olds` is `Props<Res> | undefined`.
- Branch naming ruleset requires `^(main|(feat|fix|chore|docs|refactor|test|ci|build|perf|renovate)/[a-z0-9][a-z0-9._/-]*|release-x.y.z)$`.

### Gates

- `pnpm build` (tsc), `pnpm test` (vitest), `pnpm format` = `biome check
  --write .` — **WHOLE-TREE rewrite**: `pnpm format` rewrites ~60+
  unrelated files (the css-quote-loop failure class). NEVER run it bare.
  Scope biome to touched files:
  `./node_modules/.bin/biome check src/composite/zone.ts docs/x.md`.
  If a polluted tree was already committed/bookmarked: `jj restore --from
  <clean-old-head> --to @` reverts EVERYTHING including your own fixes —
  re-apply the fixes afterward and re-run gates before re-pushing.

### Renovate

- The org-standard `postUpgradeTasks` shape (from devlib/identities):
  `allowedCommands: ["nix fmt"], commands: ["nix fmt"], executionMode:
  "branch", fileFilters: ["**/*.nix"], installTools: { "nix": {} }`.
  `postUpgradeTasks.nixFmt` is NOT a valid option — it freezes all
  Renovate PRs repo-wide (fixed in PR 18).

### Board / lifecycle

- Issues carry `- [ ]` ledgers; verify each item with `gh api` evidence
  before closing (issue #3 closed with rulesets/tag/lockfiles evidence).
- Landing: `gh pr merge --squash --admin` (Landing protections ruleset
  blocks self-approval); stacks land top-first via `gh stack merge`, which
  cannot bypass merge requirements — every selected PR must pass its gates.
  Restack children with `jj rebase -r <child-change-id> -d <new-parent-head>`
  and a sideways push.
