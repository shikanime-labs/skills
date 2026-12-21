# Nix Authoring

When editing Nix in an org repo, this file carries the concrete repo
names, paths, and shapes.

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
`sks-edit`.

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
  `sks-edit` references/text.md. A comment that restates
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
   `references/nix.md`.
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
   (`cmp` the rendered files). Detail: `references/nix.md`.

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
   `references/nix.md`.

3. **`let ... in` over parenthesized access.** Never write an
   `(expr).attr` access chain, and never extend a record with a
   `(record) // { override }` chain — use the two-binding form
   instead. Put distinguishing fields on the master record itself,
   not per-consumer overrides; a `url ? "http://…"` default silently
   wins. Detail: `references/nix.md`.

4. **No explanatory comments. Name the intermediate instead.** A
   comment that only labels a chunk is a symptom the chunk should be
   named (`svcAccountResources`, not a comment above the list).
   Detail: `references/nix.md`.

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
"machines"/"manifests" class names live in `references/nix.md`; the
per-class details (sops-nix wiring on machines flakes, generated-YAML
discipline on manifests flakes) live in
`references/nix.md` — read it when the repo could be either class
and the edit touches sops wiring or rendered YAML.

## Running nix on this host

Host execution routes and the fetcher-cache purge:
`references/nix.md` — load when `nix` is missing from a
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
afterwards, see `references/nix.md`.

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
  `git restore` every path that is not yours.
- **`nix fmt` is a dev-shell write too, and it can revert YOUR edit.** In a
  devlib/treefmt flake the formatter runs through the shell's enter hook, so a
  scoped `nix fmt` can regenerate a file back to its committed state while
  printing `formatted N files` success — the sorter's write is silently undone
  and `git status` then shows the file unmodified, which reads exactly like
  "nothing to do". Re-hash every file you just wrote (`md5 -q <f>`) immediately
  after `nix fmt` and compare against the hash taken before; re-apply if it
  moved. For a shell-free format check run the pinned binary directly
  (`ls /nix/store/*-nixfmt-*/bin/nixfmt` then `nixfmt --check <f>`). Trust the
  hash, never the formatter's summary line or the tool's own "N blocks sorted"
  report. Prove a
  workflow-generator change by diffing the rendered `.github/workflows/`
  file against the generator's output, never by comparing block names: a
  step edited inside an existing workflow keeps its name, so a name diff
  shows only additions and removals. Never evaluate
  `devShells.<system>.default.config`: a devenv shell derivation exposes no
  `config`.
- **`The option \`services.firewall\` does not exist` names a mangled parent,
  not a typo.** The assignment landed in the wrong enclosing block —
  `firewall.allowedTCPPorts` written inside `services = { … }`. Read the block
  header the insertion sits in before adding an option, and prefer joining an
  existing list in the host's own block over a fresh dotted assignment
  elsewhere.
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
  `references/nix.md`.
- **Scripted multi-indent rewrites collide across indent levels.** A
  `str.replace('    token;\n', '')` aimed at 4-space lines also matches the
  tail of a 6-space line, leaving an indent artifact fused onto the next
  line. Process the deeper-indented pattern first or rewrite line-by-line,
  and assert replacement counts per pattern.
- **Deleting a module: grep the basename, not the path.** Relative importers
  (`./ai.nix`) evade a path-form grep (`profiles/ai`); search both forms in
  one pass. Enumerate every importer before deleting, then relocate each
  importer's required residue into that importer's own profile.
- **Centralizing host-level bits into a shared profile: enumerate the import
  graph first.** A bit belongs in the shared base only when every host that
  imports it needs it; per-host values (ports, key paths) stay per-host —
  move only the universal residue.
- **Bulk `nix eval` verification exceeds one tool call.** Batch 3–4 hosts per
  call, redirect each host to its own log, and read the log's TAIL — the head
  shows nix's dirty-tree warning, not the result. A batch killed by a tool
  timeout leaves one host mid-eval (`interrupted by the user`); identify it
  from its log. Re-run that host and every host whose log lacks a
  successful `.drv` path — a batch can stop before a host ever starts,
  and a host that never started writes no log at all. Settle success on
  a clean exit AND a `.drv` path in the log: a failing eval can print a
  `.drv` path in a thrown trace before it fails, and merged logs make
  the path alone look like success.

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
`--override-input` eval recipe in `references/nix.md`.

## See also

- `sks-delegate` — isolate this unit in a fresh workspace before editing.
- `sks-commit` — commit shape with the Automata co-author trailer.
- `sks-dev` — branch / push / landing; carries the
  `nix fmt` whole-tree caveat.
- `sks-review` — the reviewer lens that enforces YAGNI on the PR.
- `automata-gh-auth` — git identity, signing, and force-push mechanics.

## Shikanime Org Conventions

Load when editing Nix in a shikanime repo: the class names below map to
these concrete repos.

- Orgs: `shikanime-labs` and `shikanime-studio`; checkouts at
  `~/Source/Repos/github.com/<org>/<repo>`.
- machines-class fleet-config repo: `shikanime-labs/machines` — NixOS /
  nix-darwin / Home Manager flake (flake-parts + devlib), carries sops-nix
  with per-host `secrets/<host>.enc.yaml` and shared modules `modules/`.
  Convention from this repo: no explanatory comments in `.nix` files —
  the closed-class bar in `sks-edit` references/text.md
  governs.
- manifests-class render repo: `shikanime-labs/manifests` — kustomize /
  Flux render; Nix generates kustomization YAML (`apps/<app>` trees carry
  `.enc.*` files a whole-tree `nix fmt` can corrupt).
- Commits carry the Automata co-author trailer
  `Co-authored-by: Automata <automata@shikanime.studio>` (see `sks-commit`).

## Pinned Flake Inputs: Pinning, Normalizing, and Proving

Deep-dive procedures for flake inputs whose rev is pinned in
`flake.lock`. The short rules live in SKILL.md ("Flake inputs and pins").

## Pinning the lock to a chosen rev

To pin the lock to a chosen (possibly older) rev while keeping the input
floating in `flake.nix`:

1. Temporarily set the input URL to the pinned form:
   `url = "github:owner/repo/<rev>"`.
2. Run `nix flake update <input>`.
3. Revert the URL to the plain `github:owner/repo` form.

The lock keeps `rev`, `narHash`, and `lastModified` while the input floats
again.

After dropping a URL rev pin, normalize that input's `original` field in
`flake.lock` to the floating form — strip `rev` from `original`, keep
`owner`/`repo`/`type` — so the lock matches the plain URL. Verify with
`nix flake lock`: a clean run that leaves the lock byte-identical proves
consistency without re-resolving.

## Prove a new option before its PR merges

When a machines-class consumer needs an option that lives in a pinned flake
input, prove the wiring before the upstream PR merges:

```bash
nix eval --accept-flake-config \
  --override-input <input> /path/to/worktree \
  .#nixosConfigurations.<host>.config.<path>
```

Run it against the consumer repo: it renders the would-be config through
the real host eval — no lock bump needed. Verify BOTH sides (the server
role renders the option, the agent role renders nothing) and record the
override-eval output as interim evidence in the upstream PR body when its
CI is delivery-impaired. The post-merge lock bump then re-proves it
through the real lock with no override.

## Check the pinned input for an existing knob first

Before adding a raw `services.knix.manifests.<name>.content` entry in a
consumer repo, grep the pinned input's module tree for the chart/manifest
name:

```bash
grep -rn '<chart-name>' <input-worktree>/modules/
```

The option may live in a module file whose name does not match the chart.
A module already rendering that manifest collides with a duplicate
attrSet definition at eval, and it usually exposes a freeform
`extraConfig` knob whose `recursiveUpdate` merges your values into the
same manifest. Prefer the typed knob over a hand-rolled manifest, and make
the merged `valuesContent` (not just the unchanged agent toplevel) the
eval evidence in the PR body.

When the grep was skipped, the eval collision is the discovery, not an
error to fight: read the module the merge marker names for its knob and
rewire the consumer block through it
(`services.knix.<addon>.extraConfig.<path> = { ... }` in the consumer's
profile), never a parallel `manifests.<name>.content`.

Confirm the merge by rendering the knob's own output:

```bash
attr=".#nixosConfigurations.<host>.config.services.knix"
nix eval --raw "$attr.manifests.<name>.content.spec.valuesContent"
```

and check that the agent-role toplevel drv is byte-identical pre/post edit
— collateral-free is part of the evidence.

## Style Checklist Detail

Worked detail for the style checklist in `SKILL.md`. Load when a
checklist item needs its mechanics, examples, or proof procedure.

## 1. nix fmt scope and proof

For a single-file edit in a repo that is all-Nix (e.g. a profile module),
   `nix fmt <file>` is fine. On current Nix the flake takes no `.#`
   positional before `--`; passing one hands treefmt the literal path `.#`
   and it fails before touching anything, which reads exactly like a
   no-op. The working form for a handful of files in a mixed repo:

   ```bash
   nix fmt --option warn-dirty false --accept-flake-config -- <file> <file>
   ```

   Then prove the run: hash the touched files before and after and require
   equality with your evaluated tree. `formatted 2 files (2 changed)` counts
   files treefmt visited, not bytes it altered — a tree that was already
   clean prints the same line.

**A probe that prints nothing has not run.** Empty output, an error line, and
a genuine `<UNSET>` are indistinguishable in a transcript, and a failed
probe reads exactly like a negative result. Three shapes fail silently:

- Resolve the binary by absolute path before `env -i`: an HM-profile
  `nu` lives on `PATH` only through the profile symlink, and stripping
  `PATH` makes the probe fail with `No such file or directory`, not with
  the value you wanted.
- Print a positive sentinel on the unset branch instead of relying on
  emptiness — `$env.X? | is-empty` then `print "<UNSET>"`; the `//`
  fallback operator rejects a string operand on recent nushell and the
  whole expression dies.
- Test the probe expression on its own before composing it into the real
  run: a syntax error inside the probe indicts the probe, not the config.

Never discard a probe's stderr while establishing a fact. A missing binary
and an unset variable produce the same empty stdout, and `2>/dev/null`
promotes the first into the second. Keep stderr, read the exit code, and
require a printed value on every branch before the result counts.

## 2. Sorting, fusion, and the fold

**Every attrset in a `.nix` file is key-sorted, and dotted assignments
   fuse at their common ancestor.** Sorting is systematic: any record in a
   file you touch is sorted, including pre-existing ones you did not author —
   sort them in the same change rather than leaving them for later. Dot
   notation is reserved for a path with no sibling: the moment two or more
   assignments share an ancestor path, they fuse into one record literal at
   that ancestor (keys sorted). Pattern:

   ```nix
   # `foo.bar` has no sibling — dotted stays
   foo.bar = v;

   # two entries share ancestor `foo.bar` — fuse there, keys sorted
   foo.bar = {
     baz = v1;
     qux = v2;
   };
   ```

   The ancestor is the longest path the entries share; fuse at that depth,
   not higher. When editing an existing parent that already uses a record
   literal, keep the merged record even if you are only touching one leaf:
   always merge into the attrset rather than splitting a record into dotted
   single-leaf assignments.

   The same rule covers top-level module-body attributes, not just keys inside
   a record: a new dotted attribute in a host configuration or module goes at
   its sorted position among the EXISTING top-level attributes (verify the
   neighbors and place between them), not wherever the insertion happened to
   be convenient — reviewers read top-level order as part of the house style.

   `imports` is the one global exception to key sorting: it stays first in
   every module, whatever the repo or file, because it is the first attribute
   the module system evaluates and every later attribute may depend on what
   it brings in. Sort everything around it; never sort `imports` into the
   alphabetical order of its siblings.

   When a review names a convention (sorted, no comments) instead of a
   target line, place the edit by the convention read from the live file,
   not by reproducing the block the reviewer saw: the original block can
   itself violate the convention, and copying it verbatim re-ships the
   drift. Fold convention corrections into the SAME amend as the named
   edit — a second convention-only force-push costs a CI re-run and
   reopens review for content nobody disputed. The fold itself: machines-
   class checkouts are plain git — amend the named commit with
   `git commit --amend` and push with an explicit lease
   (`git push --force-with-lease=<remote>/<branch>:<expected-sha>`);
   identity and signing mechanics live in `automata-gh-auth`. An amend or
   rebase rewrites the commit id, so re-sign the rewritten commit and
   re-verify through `commits/<sha>` `.commit.verification.verified`.
   Deleting a PRE-EXISTING comment that was attached to a line you moved or
   fused is part of the fold, not a regression: a comment that restated the
   value (`# Use host-gw …` above `backend = "host-gw"`) fails the bar
   wherever it sits. Keep only comments that carry an unreachable fact (a
   hardware note on an interface) — and move those WITH their key when the
   sort relocates it. The byte-identical proof spans EVERY host the flake
   builds, not one: render the touched attribute for all of them at the old
   and new revision (`nix eval --raw .#nixosConfigurations.<h>.<path>` per
   host into two files) and `cmp` the files.

   For a pure reorder, two cheaper proofs cover the WHOLE config instead of the
   touched attribute, and both belong in the commit message. Line-multiset
   equality per file — the added lines and the removed lines must hash the
   same:

   ```bash
   git diff -U0 -- <f> | grep '^+[^+]' | sed 's/^+//' | sort | md5 -q
   git diff -U0 -- <f> | grep '^-[^-]' | sed 's/^-//' | sort | md5 -q
   ```

   Derivation-path identity — capture each host's toplevel drv and any image
   drv before and after the sort, then diff the two registers:

   ```bash
   nix eval --raw .#nixosConfigurations.<h>.config.system.build.toplevel.drvPath
   nix eval --raw .#darwinConfigurations.<h>.config.system.build.toplevel.drvPath
   nix eval --raw .#packages.<system>.<image-attr>.drvPath
   ```

   Identical drvPaths prove value-identity tree-wide, including records no
   attribute probe was written to cover.

### Silencing a stateVersion advisory

Home-manager warns when an option's default is about to flip at a newer
`stateVersion`. The warning describes a BEHAVIOR change, so silencing it
is a real config change, not a warning-only edit — prove it as one.

1. Read the option in the pinned input at the locked rev and state what
   the non-default value turns on. The default-flip path is the risk:
   `programs.nushell.loadSessionVariables = true` makes HM manage
   `env.nu` and source `hm-session-vars.nu`.
2. Enumerate every context the change reaches, not the one that prompted
   it. Ask who INHERITS a value the change now overwrites. The HM loader
   skips only when `__HM_SESS_VARS_SOURCED` is set and its changed-set is
   "new or different", so an inherited value that differs is replaced —
   a remote `ssh -A host <shell>` runs as a non-login shell, the guard is
   unset, and a forwarded `SSH_AUTH_SOCK` is clobbered by the user's
   session-variable socket.
3. Grep the tree for every launcher of the thing being changed. If every
   launcher already runs under a login shell, the option adds nothing and
   the advisory should stay. A truthful warning is cheaper than a silent
   regression; say so in the PR body and let the title name what was
   actually silenced.
4. Treat a review-bot finding that names an inherited-value overwrite as
   confirmed until a counterfactual disproves it. Reproduce it with the
   inherited value set, the generated config sourced, and a positive
   sentinel on each branch. A finding that reproduces is a regression the
   diff introduced: remove the line rather than narrowing it.

## 3. let bindings and overrides

**`let ... in` over parenthesized access.** Never write an
   `(expr).attr` access chain (e.g. `(pkgs.formats.json { }).generate`),
   and never extend a record with a parenthesized `(record) // { override }`
   chain. Bind the expression to a name in a `let` and select on the name,
   even for a single use site. The binding site is where a reader looks for
   what the value is. A record that needs one field overridden is two named
   bindings in sorted `let` order: the filtered original, then the override
   built from it —

   ```nix
   let
     nixtar =
       builtins.head (builtins.filter (p: p.name == "nixtar") workstationPeers);
     nixtarPeer = nixtar // { url = "https://nixtar.<tailnet-domain>:9900"; };
   in
   ```

   Reaching for the parenthesized chain first is the habitual miss; go
   straight to the two-binding form.

   But first ask whether the override belongs on the record at all. When a
   derived list (`meshPeers`, `a2aTargets`, anything `filter`ed from a
   master list) has become the one funnel every consumer reads, a per-
   consumer override binding is a second source of truth: every new consumer
   must remember to apply it, and one that reads the master list directly
   silently gets the wrong value. Put the distinguishing field on the master
   record itself (`url = "https://…"` on the peer entry) so every consumer
   inherits it; the two-binding form is for an override that must NOT leak to
   the other consumers. Test for a shared default that silently wins: a
   `url ? "http://…"` default on a render helper means an entry without a
   `url` dials the default scheme, which breaks against a TLS-only port.

## 4. Naming over comments

**No explanatory comments. Name the intermediate instead.** A comment that
   exists only to label a chunk of a list or expression is a symptom that the
   chunk should be named. Prefer:

   ```nix
   let
     svcAccountResources = [ sa.yaml rbac.yaml ];
     probeResources = [ liveness.yaml readyness.yaml ];
   in  svcAccountResources ++ probeResources
   ```

   over a commented concatenation:

   ```nix
   # few stuffs related sa a b c
   [ sa.yaml rbac.yaml ]
   # other stuffs related probes y i
   ++ [ liveness.yaml readyness.yaml ]
   ```

   The name `svcAccountResources` carries what the comment would have said,
   and a reader does not have to match a comment to the lines beneath it.
   Comments that survive this refactoring are the closed classes of
   `sks-edit` references/text.md — facts unreachable from
   the repository; the rest are deleted.

## 5. callPackage-able lib helpers

When a fleet repo's `lib/` helper files (`rec { mkX = …; }` pure-function
sets) should load via `pkgs.callPackage` instead of `import`:

- Verified mechanics: `pkgs.callPackage` accepts a bare `.nix` file — no
  directory/`default.nix` needed; it injects `lib` from the pkgs scope; a
  data-only lib works as `{ ... }: rec { … }` (the no-arg form evaluates).
- Transform: wrap the file as `{ lib, ... }: rec { … }`; drop the per-helper
  `lib` parameter so helpers close over the package's lib — but a helper
  inheriting an EXTENDED `lib` (plugins add accessors) must thread
  `{ lib ? pkgs.lib, ... }` through instead of closing over the package
  scope, or the extended accessor silently disappears; add `pkgs` to
  every consumer module's header; replace `x = import ../lib/y.nix;` with
  `x = pkgs.callPackage ../lib/y.nix { };`; drop `inherit lib` from call
  sites.
- Verify with a full eval of EVERY buildable target (per-host toplevel
  `.drvPath` plus package images) — `nix-instantiate --parse` cannot catch
  callPackage scope errors.

## Repo Shape Differences: Machines vs Manifests Nix

Loaded by `sks-edit` when the repo could be either class
and the edit touches sops wiring or rendered YAML. The style rules are
identical; only the surface differs.

## Machines-class flakes

Machines-class flakes (NixOS / nix-darwin / Home Manager,
flake-parts + the shared lib): the flake carries sops-nix, per-host
  `secrets/<host>.enc.yaml`, and the shared modules under `modules/`. When
  you touch sops-nix wiring, the sops side (recipients, templates,
  `sopsFile`) is a secret edit — involve `sks-edit`
  for the `.enc.*` part. The Nix part is this skill.

## Manifests-class flakes

Manifests-class flakes (kustomize / Flux render, kustomization YAML as
Nix output): the Nix here generates YAML. Sorting and formatting still
  apply to the Nix; the generated YAML sorting and structure are the
  manifests skill's territory. Do not hand-edit the generated YAML to
  "fix" sorting — fix the Nix that produces it, then re-render.

## Running Nix on This Host

Host execution routes for `nix` commands. Load when `nix` is
missing from a tool PATH or `nix eval` reports disk-full on a
cache.

- The execute_code kernel does not carry `nix` on its PATH. Route `nix fmt`,
  `nix flake lock`, and `nix eval` probes through the terminal tool with
  the checkout as workdir; keep the file edits themselves in
  patch/execute_code.
- When `nix eval` dies with ENOSPC in ANY shape — `database or disk is full`
  on a sqlite/packfile under `~/.cache/nix/`, or `creating file
  "/nix/store/tmp-…": No space left on device` mid-eval — purge the fetch
  caches (`rm -rf ~/.cache/nix/tarball-cache-v2`, ~1 GiB of pure cache) and
  retry BEFORE reading anything into the error: the fetcher cache's git-pack
  writes hit ENOSPC transiently, so `df` shows free space again by the time
  you look, and an eval that died on ENOSPC is not a config defect. Re-read
  the tail of the error to confirm which failure it was — a real option error
  hides behind the same truncated trace.

## Runtime-Assigned Addresses and systemd-Resolved Coupling

Deep-dive behind the SKILL.md pitfall "never hardcode a runtime-assigned
address into a host or fleet profile".

## Prefer framework-guaranteed addresses

Never hardcode a runtime-assigned address (ClusterIP, pod IP) into a host
or fleet profile — the operator rejects such PRs outright. Fix at the root
in the repo that owns the mechanism (the knix host module, not a machines
band-aid), preferring addresses the framework itself guarantees:

- loopback for hostNetwork DaemonSet metrics — node-local-dns serves its
  coredns-compatible metrics on `127.0.0.1:9253`;
- a chart-documented link-local constant, exposed as an overridable option
  default.

## When the alternative is a resolved route-domain binding

When the alternative is a systemd-resolved route-domain binding
(`~svc.cluster.local` to the node-local address), flag the coupling in the
PR:

- a global `DNS=` also serves non-route queries when links carry no DNS, so
  host DNS then rides the cluster forwarding chain (bad for roaming hosts);
- adding a public secondary to the global list breaks route-domain affinity
  (the public NXDOMAIN wins over node-cache's answer).

Prove reachability live on a real host — an ssh probe, or a
`/run/systemd/resolved.conf.d` drop-in test that you remove afterwards —
before proposing either shape.
