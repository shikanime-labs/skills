---
name: sks-edit-nix
description:
  "Use when authoring or editing Nix in an org repo: nixfmt-sorted style,
  single-use let bindings, no explanatory comments, YAGNI on new options,
  flake-input pinning, and nix-eval proof."
version: 0.4.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - nix
      - nixos
      - nix-darwin
      - style
      - sorting
    related_skills:
      - sks-delegate
      - sks-commit
      - sks-dev
      - sks-review
      - sks-context
      - automata-gh-auth
platforms:
  - linux
  - macos
  - windows
---

# Nix Authoring

When editing Nix in an org repo, read `references/shikanime.md`
for the concrete repo names, paths, and shapes.

Write Nix in an org repo (the machines- and manifests-class repos, and any
other flake-parts / nixpkgs consumer) the way the repo already reads it:
sorted, minimal, no prose in the source, no option surface that only covers a
case the defaults already handle.

## When to Use

- Writing or changing `.nix` in an org repo — profile modules, flake
  outputs, package wraps, kustomization renders, any Nix surface.
- Deciding whether a new option, wrapper, or helper is worth adding.
- Bumping, pinning, or overriding a flake input in `flake.lock`.
- Proving a config change through `nix eval` before or after a PR merges.
- Applying `nix fmt` and verifying the result did not corrupt a non-Nix file.

Don't use for: editing the YAML/Kubernetes side of a manifests app — that is
the manifests skill. Don't use for sops-encrypted secret files — that is
`sks-edit-sops-secrets`.

## The defaults that already cover most things

The repo norm is boring on purpose: the tooling enforces the mechanical pieces
and the reviewer enforces the YAGNI piece. Before you add anything, check that
the default stack does not already cover it:

- **Formatting** — `nix fmt` (treefmt) owns formatting. Do not hand-align,
  do not hand-sort keys, do not invent a custom style on top of it. If a
  file you touch
  is Nix, `nix fmt` it. If a file is not Nix, do not run `nix fmt` across it —
  see the gotcha about `.enc.*` and the broader `nix fmt` whole-tree caveat in
  `sks-dev`.
- **Sorting** — sorted keys are the house style, enforced by `nix fmt`/treefmt
  where configured and by reviewer otherwise. Write sorted; do not write
  unsorted and promise to "sort later".
- **Comments** — prohibited by default. Extract a subfunction or bind a
  named intermediate; structure carries what a comment would have said
  (see rule 4 below). A comment passes only the unreachable-fact bar —
  workaround trick, algorithm source, external service error quirk,
  non-obvious invariant — stated once in
  `sks-edit-text` references/comment-policy.md. A comment that restates
  what the line does is deleted on sight.
- **JSON output** — when a module needs to emit JSON, bind the format once
  at the top of the file (`let json = pkgs.formats.json { };`) and reference
  `json.generate` — never an inline `pkgs.formats.json { }` at each use site
  and never a `(pkgs.formats.json { }).generate` parenthesized-access chain;
  the repo style is `let ... in`, even for a single use site. This is a hard
  floor: never drop to `builtins.toFile` + `builtins.toJSON`, even when a
  module-scoped eval reports `pkgs` undefined. That error means the module
  header does not bind `pkgs` — add it to the parameter set
  (`{ config, lib, pkgs, ... }:`) and keep the idiom. The primitives render
  byte-identical output but skip the format's validation and read as a style
  regression; the eval failure is a header-args defect, not license to
  downgrade.
- **Module/function header** — the top-level parameter is `{ ... }:` when
  anything is bound (ellipsis catch-all, not `_:`), and when a file's
  top-level lambda binds nothing the header is dropped entirely:
  `_: ...body` becomes just the body. An unused `_:` is a defect, not a
  placeholder.
- **New options / new attrs** — add only when a real consumer needs a distinct
  knob. An option that duplicates a default, wraps another option with no added
  behavior, or exists "in case we need it" is tech debt, not insurance.

The rule of thumb: if the default already does it, do not add a layer.

## The highest available abstraction first

Before writing any custom machinery — a oneshot unit, a tmpfiles copy
rule, a refresh timer, a wrapper script — enumerate the declarative
surfaces that may already solve it, top down:

1. **The NixOS module option tree** — `users.groups.<name>.gid`,
   `users.users.<name>.extraGroups`, `fileSystems`,
   `systemd.services.<name>.*` options, `systemd.tmpfiles.rules`. Most "make the
   system do X" asks are one option assignment. When a tmpfiles rule IS the
   right tool, it goes through `systemd.tmpfiles.rules` — the option wired into
   `systemd-tmpfiles-setup.service` — not a hand-dropped
   `environment.etc."tmpfiles.d/*.conf".text`.
2. **Options beyond the ones already known** — search before inventing:
   `nix eval .#nixosConfigurations.<host>.options`, or grep the nixpkgs
   module sources for the resource about to be hand-rolled. Before adding a
   raw `services.knix.manifests.<name>.content` entry, grep the pinned
   input's module tree for an existing typed knob — procedure in
   `references/pinned-inputs.md`.
3. **Hand-written units, scripts, and copy logic** — last resort, only
   when no option composes what is needed.

Every copy of a credential is a rotation hazard and a second thing that
can break; reading in place usually deletes the whole problem.

- Real example (service user could not read a projected token at mode `640`
  `root:107`): discarded drafts — a oneshot copy unit, a tmpfiles `C+` rule
  plus refresh timer — all replaced by reading in place:

```nix
users.groups.kubernetes-token.gid = 107;
users.users.hermes.extraGroups = [ "kubernetes-token" ];
```

Rule: a file-permission denial for a service user is almost always a
missing group declaration (right gid) plus an `extraGroups` membership —
not copy/sync machinery.

## Style checklist

1. **Run `nix fmt` on the files you touched.** One scope at a time for
   nix repos that carry non-Nix files — a whole-tree `nix fmt` rewrites
   unrelated files and can corrupt `.enc.*` in manifests. Working form
   for a handful of files:

   ```bash
   nix fmt --option warn-dirty false --accept-flake-config -- <file> <file>
   ```

   Prove the run byte-identical for EVERY host the flake builds
   (`cmp` the rendered files). Detail: `references/style-checklist.md`.

2. **Every attrset in a `.nix` file is key-sorted, and dotted assignments
   fuse at their common ancestor.** Sort every record in a file you
   touch, including pre-existing ones: dotted assignment is for one
   leaf, and two or more sharing an ancestor fuse into a record
   literal with sorted keys — the house norm. `imports` stays first
   in every module — the one exception to key sorting. Place edits
   by the convention read from the live file, fold convention
   corrections into the same amend (deleting a comment that restated
   the value is part of the fold), re-sign rewritten commits, and
   re-verify through `.commit.verification.verified`. Detail:
   `references/style-checklist.md`.

3. **`let ... in` over parenthesized access.** Never write an
   `(expr).attr` access chain, and never extend a record with a
   `(record) // { override }` chain — use the two-binding form
   instead. Put distinguishing fields on the master record itself,
   not per-consumer overrides; a `url ? "http://…"` default silently
   wins. Detail: `references/style-checklist.md`.

4. **No explanatory comments. Name the intermediate instead.** A
   comment that only labels a chunk is a symptom the chunk should be
   named (`svcAccountResources`, not a comment above the list).
   Detail: `references/style-checklist.md`.

5. **Single-responsibility functions and values.** When a derivation, function,
   or let-binding does two things that could be described with two names, split
   it. A value named for what it *is* (e.g. `baseImage`, `extraArgs`,
   `monitoringResources`) is cheaper to review than a value named for how it is
   *used* (e.g. `finalImage` with a body that also adds args). Split until
   each name answers "what is this?" in one breath; if the answer reads
   "this is X and also Y", it is two values.

6. **One logical change per commit.** A Nix refactor that also renames ten attrs
   and adds a new option and retires an old one is four changes. Split so the
   diff reads as one decision each.

7. **New option = real consumer.** Before adding an option, argument, or config
   knob, ask: is there a consumer that will use a non-default value here? If the
   answer is "maybe later", the option is premature. Default it, do not expose
   it.

## What not to add (YAGNI catalog)

These are the recurring over-additions this skill is here to cut. If you catch
yourself doing one, stop and ask whether the default already covers it.

- **A wrapper module that re-exposes another module's option with the same
  default.** That is one line that adds surface and zero behavior. Remove it.
- **A package wrap that only sets the default flags the upstream wrapper already
  sets.** If the upstream already builds what you want, use it directly.
- **An `(expr).attr` access chain.** Bind with `let ... in` and select on the
  name, single use site or not.
- **A comment that restates the code.** Delete it.
- **A `with` import used to shave a few keystrokes across a wide scope.**
  Explicit is better than implicit here; `with` obscures where names come
  from. Prefer explicit references unless the scope is genuinely small and
  obvious.
- **A default that mirrors upstream default.** If the Nixpkgs default is already
  what you want, do not restate it as a local default — that is a future drift
  source.

## Repo shape differences (machines vs manifests Nix)

The style is the same; the surface differs. Concrete org repos behind the
"machines"/"manifests" class names live in `references/shikanime.md`; the
per-class details (sops-nix wiring on machines flakes, generated-YAML
discipline on manifests flakes) live in
`references/repo-shapes.md` — read it when the repo could be either class
and the edit touches sops wiring or rendered YAML.

## Running nix on this host

Host execution routes and the fetcher-cache purge:
`references/running-nix.md` — load when `nix` is missing from a
tool PATH or `nix eval` reports disk-full on a cache.

## Flake inputs and pins

- **Never hand-edit a `rev` in `flake.lock`.** A hand-edited rev leaves a
  stale `narHash` that fails at eval time — always run
  `nix flake update <input>` so rev, narHash, and lastModified move
  together.
- **Pins live in `flake.lock`, never in `flake.nix` input URLs.** Keep
  `flake.nix` input URLs plain (`github:owner/repo`); pinning a rev or ref
  into the URL string is rejected — the lock is the only place a commit pin
  belongs, so `nix flake update` semantics stay uniform.
- **No fork pins.** When a fork of a flake input exists only to carry a
  small build fix, do not pin the input to the fork — keep the upstream
  URL and apply the fix locally in the consumer repo: `overrideAttrs`
  adding the missing input (`buildInputs = prev.buildInputs ++ [ pkgs.zstd ];`),
  or a patch file. Fork pins silently drift from upstream and hide the
  fix's real scope.
- Before deciding whether a fork commit is still needed, verify it is
  actually upstream — do not trust the compare numbers alone:
  `gh api repos/<upstream>/<repo>/compare/<forkuser>:<rev>...main` reads
  base=fork-rev, so `behind_by: 1` means main is MISSING the fork commit
  (easy to read backwards); settle it by grepping the upstream raw file
  for the actual change.

To pin the lock to a chosen (possibly older) rev and normalize the lock
afterwards, see `references/pinned-inputs.md`.

## Pitfalls

- **`nix fmt` is whole-tree by default in these flakes.** A bare `nix fmt` in a
  repo that also carries non-Nix files rewrites everything treefmt owns and can
  corrupt `.enc.*`. Scope it to the Nix trees you touched. See
  `sks-dev` "Formatting: nix fmt + markdown".
- **`nix fmt` does not sort the way a human would sort a mixed record.** If
  treefmt's nix formatter is configured, it owns sorting; do not hand-sort
  around it. If it is not configured for a given repo, sorting is a reviewer
  check, and the written file should already be sorted.
- **Entering a dev shell is itself a write.** `nix develop` (and anything that
  needs the shell, such as a devenv task listing) runs the shell's enter hook,
  which regenerates the tree. On one flake repo it rewrote 17 unrelated files
  including `secrets/*.enc.yaml`. Never enter the shell to prove something
  about a diff. Gate with `git status --porcelain` straight after, and
  `git restore` every path that is not yours. Prove a
  workflow-generator change by diffing the rendered `.github/workflows/`
  file against the generator's output, never by comparing block names: a
  step edited inside an existing workflow keeps its name, so a name diff
  shows only additions and removals. Never evaluate
  `devShells.<system>.default.config`: a devenv shell derivation exposes no
  `config`.
- **A comment that survives `nix fmt` is not automatically a justified
  comment.** The formatter keeps it; the reviewer still asks why it exists.
  If the answer is "it explains the line", delete it.
- **Adding an option is cheap now and expensive later.** Every option is a
  contract: someone must document it, someone must test it, and someone must
  retire it if it becomes wrong. Only add it when a non-default value is
  actually in flight.
- **Never hardcode a runtime-assigned address (ClusterIP, pod IP) into a
  host or fleet profile** — the operator rejects such PRs outright. Fix at
  the root in the repo that owns the mechanism (the knix host module, not
  a machines band-aid), preferring addresses the framework itself
  guarantees: loopback for hostNetwork DaemonSet metrics, or a
  chart-documented link-local constant exposed as an overridable option
  default. The systemd-resolved route-domain deep-dive is in
  `references/runtime-addresses.md`.

## Verification

```bash
# Nix files you touched are fmt-clean
nix fmt -- --check   # or scoped: nix fmt <path>

# no explanatory comments left on the lines you added
grep -nE '^ *#' <file>.nix       # review survivors; delete the obvious ones

# new option has a real consumer
grep -rn "<new-option>" .          # one non-default consumer, or drop it

# the staged diff is only the Nix you intended
git diff --cached --name-only | grep -E '\.nix$'
```

When a machines-class consumer needs an option that lives in a pinned
flake input, prove the wiring before the upstream PR merges with the
`--override-input` eval recipe in `references/pinned-inputs.md`.

## See also

- `sks-delegate` — isolate this unit in a fresh workspace before editing.
- `sks-commit` — commit shape with the org co-author trailer.
- `sks-dev` — branch / push / landing; carries the
  `nix fmt` whole-tree caveat.
- `sks-review` — the reviewer lens that enforces YAGNI on the PR.
- `automata-gh-auth` — git identity, signing, and force-push mechanics.
