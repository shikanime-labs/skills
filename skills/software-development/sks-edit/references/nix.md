# Nix Authoring

Write Nix in an org repo the way the repo already reads it: sorted, minimal,
no prose in the source, and no option that only covers a case the defaults
already handle. The YAML side of a manifests app is
`references/kubernetes-manifests.md`; encrypted files are
`references/sops-secrets.md`.

## Contents

- Style rules
- What not to add (YAGNI catalog)
- The highest available abstraction first
- Modules, users and flakes
- Let bindings and overrides
- callPackage-able lib helpers
- Flake inputs and pins
- Check the pinned input for an existing knob first
- Prove a new option before its PR merges
- Formatting and proof
- Silencing a stateVersion advisory
- Machines-Class and Manifests-Class Flakes
- Running Nix on This Host
- Runtime-Assigned Addresses and systemd-Resolved Coupling
- Pitfalls
- Verification

## Style rules

1. **Sort every attrset, `imports` first.** Sorting covers top-level module
   attributes and the records already in a file you touch. `imports` is the
   one exception: it stays first in every module.

2. **Fuse assignments at their common ancestor.** Dotted assignment is for one
   leaf; two or more that share a parent become a record literal with sorted
   keys, at the longest path they share:

   ```nix
   foo.bar = v;

   foo.bar = {
     baz = v1;
     qux = v2;
   };
   ```

3. **No explanatory comments.** The bar is `references/text.md`; a comment that
   restates the line is deleted on sight, also a pre-existing one on a line you
   move. Name the intermediate instead (`svcAccountResources`, not a comment
   above a list), and put the reason in the commit message. A comment that
   carries an unreachable fact moves with its key.

4. **`let ... in` over parenthesized access.** Never write an `(expr).attr`
   chain or nest a `(call { })` inside a list or an argument, even for a
   single use site. Bind it to a name and select on the name.

5. **No alias for a single value.** Read `config.networking.hostName` where it
   is used. `inherit (config.sops) placeholder;` earns its place when several
   lines read it.

6. **No blank lines inside an expression**: not after `{`, not after `in`, not
   between attributes. The formatter adds one before a top-level `let` or
   `with`, so run it last.

7. **JSON output** binds the format once at the top of the file
   (`let json = pkgs.formats.json { }; in`) and calls `json.generate`. Never
   drop to `builtins.toFile` + `builtins.toJSON`: they skip validation. When
   `pkgs` reads as undefined, the module header lacks it; add it there.

8. **Header**: `{ ... }:` when anything is bound, and no header at all when the
   lambda binds nothing. An unused `_:` is a defect.

9. **One name, one thing.** Name a value for what it is (`baseImage`), not for
   how it is used. If the answer to "what is this?" needs "and", it is two
   values. Name the wrapped upstream argument `package`, and give groups of
   the same kind names of the same form (`operatorUsers`, `hermesUser`).

10. **One logical change per commit.** A rename, a new option and a retired one
    are three changes.

## What not to add (YAGNI catalog)

If the default already does it, do not add a layer.

- **An option without a real consumer.** Someone must document, test and retire
  each one. "Maybe later" or "in case we need it" is premature.
- **A wrapper module that re-exposes another module's option with the same
  default.** It adds surface and zero behavior. Remove it.
- **A package wrap that only sets the flags upstream already sets.** Use the
  upstream package.
- **A default that mirrors the upstream default.** It is a future drift source.
  The same goes for variables and paths that repeat a tool's own default.
- **`mkDefault` or `mkForce`.** They settle a conflict that should not exist:
  put each setting in the one module that owns it.
- **A wide `with`.** It hides where names come from. Prefer `inherit (x) a b;`.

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
   raw `services.rke2.manifests.<name>.content` entry, grep the pinned
   input's module tree for an existing typed knob — procedure in
   "Check the pinned input for an existing knob first".
3. **Hand-written units, scripts, and copy logic** — last resort, only
   when no option composes what is needed. Check that the called program
   can't already do it, as `tailscale wait` replaces a polling loop. Then:
   - **A few lines that call other programs stay shell.**
   - **Parsing, computing or error handling goes in Rust**, with
     `pkgs.writers.writeRustBin` and its defaults. Write the code inside the
     Nix file, not in a `.rs` file; `''` and `${` need escaping there. Each
     machine compiles the program itself, which first downloads the Rust
     compiler.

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

## Modules, users and flakes

- **Shared modules hold common ground, host and cluster files only what
  differs**, written out literally rather than interpolated. A setting every
  consumer needs belongs in the generic module (`gh.nix`, `ai.nix`, the base),
  and sibling files keep the same shape: a difference between two hosts is
  either intended or a defect.
- **Roles compose by import**, such as follower → leader → cluster, instead of
  `role == "server"` checks spread over one file.
- **A user is a system module** that sets `home-manager.users.<name>`. Inside
  the home configuration, `config` is the home's and host settings are read
  through `osConfig`.
- **Configure a program through its module** (`programs.gh`), not by writing
  its files. Prefer an option that works on NixOS and darwin alike.
- **Flake helpers return lists**: `mkXxxModules = system: [ upstream settings ]`,
  never a single `mkXxxModule`. Their calls go at the bottom of a module list,
  the deployment module last, and `darwin.nix` mirrors `nixos.nix`.
- **Bind services to the interface that needs them**, never to `0.0.0.0`.

## Let bindings and overrides

Never extend a record with a parenthesized `(record) // { override }` chain.
Use the two-binding form, the filtered original and then the override:

```nix
let
  nixtar =
    builtins.head (builtins.filter (p: p.name == "nixtar") workstationPeers);
  nixtarPeer = nixtar // { url = "https://nixtar.<tailnet-domain>:9900"; };
in
```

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

## callPackage-able lib helpers

Load a repo's `lib/` helper files with `pkgs.callPackage` instead of `import`,
and do not pass what it already supplies (`inherit pkgs system;`).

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
- **A fix that upstream released needs the lock alone.** Bump the input before
  you override a package.

### Pin the lock to a chosen rev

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

## Check the pinned input for an existing knob first

Before adding a raw `services.rke2.manifests.<name>.content` entry in a
consumer repo, grep the repo's own profiles and the pinned nixpkgs module for
the chart/manifest name:

```bash
grep -rn '<chart-name>' modules/ <nixpkgs-worktree>/nixos/modules/services/cluster/rancher/
```

The setting may live in a file whose name does not match the chart, and a
typed option such as `services.rke2.autoDeployCharts.<chart>.values` may
already render it. Prefer the typed option over a hand-rolled manifest, and
make the rendered values (not just the unchanged agent toplevel) the eval
evidence in the PR body.

Chart `values` and manifest `content` are `types.attrs`: two files that set
the same key do NOT collide at eval, one of them is silently lost. Set each
key in one file only, and confirm it by rendering the result:

```bash
attr=".#nixosConfigurations.<host>.config.services.rke2"
nix eval --raw "$attr.manifests.<name>.content.spec.valuesContent"
```

and check that the agent-role toplevel drv is byte-identical pre/post edit
— collateral-free is part of the evidence.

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

## Formatting and proof

`nix fmt` owns formatting: do not hand-align around it. Write sorted anyway,
since the formatter does not sort in every repo. A bare `nix fmt` rewrites
everything treefmt owns (`sks-dev`), so scope
it to the files you touched:

```bash
nix fmt --option warn-dirty false --accept-flake-config -- <file> <file>
```

Do not pass `.#` before `--`: treefmt takes it as a path and fails before
touching anything, which reads like a no-op. `formatted 2 files (2 changed)`
counts visited files, not altered bytes.

**A refactor is proven by its output, not by review.** Render the touched
attribute for EVERY host the flake builds at the old and the new revision
(`nix eval --raw .#nixosConfigurations.<h>.<path>` into two files), `cmp` them,
and report "byte-identical" or the exact difference.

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

## Silencing a stateVersion advisory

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

## Machines-Class and Manifests-Class Flakes

The style is the same; the surface differs.

- **Machines class** (`shikanime-labs/machines`): NixOS, nix-darwin and Home
  Manager through flake-parts and devlib, with sops-nix and one
  `secrets/<host>.enc.yaml` per host. Recipients, templates and `sopsFile`
  follow `references/sops-secrets.md`.
- **Manifests class** (`shikanime-labs/manifests`): kustomize and Flux, where
  Nix may generate YAML. The structure of that YAML belongs to
  `references/kubernetes-manifests.md`. Never hand-edit generated YAML to fix
  its order: fix the Nix that produces it and render again.

## Running Nix on This Host

- A code-execution kernel may not carry `nix` on its PATH. Route `nix fmt`,
  `nix flake lock`, and `nix eval` probes through the terminal tool with the
  checkout as workdir; keep the file edits themselves in the edit tool.
- When `nix eval` dies with `database or disk is full` on a sqlite or packfile
  under `~/.cache/nix/`, delete the fetch cache,
  the `tarball-cache-v2` folder there, and retry before investigating the
  filesystem. The fetcher's git-pack writes hit ENOSPC transiently, so `df`
  shows free space again by the time you look, and nix refetches everything
  the cache held.

## Runtime-Assigned Addresses and systemd-Resolved Coupling

Never hardcode a runtime-assigned address (ClusterIP, pod IP) into a host or
fleet profile; the operator rejects such PRs. Fix it in the repo that owns the
mechanism (the shared profile, not one host's file). Two
kinds of address are guaranteed by the framework itself:

- loopback for hostNetwork DaemonSet metrics: node-local-dns serves its
  coredns-compatible metrics on `127.0.0.1:9253`;
- a chart-documented link-local constant, exposed as an overridable option
  default.

When the alternative is a systemd-resolved route-domain binding
(`~svc.cluster.local` to the node-local address), flag the coupling in the PR:

- a global `DNS=` also serves non-route queries when links carry no DNS, so
  host DNS then rides the cluster forwarding chain, which is bad for roaming
  hosts;
- adding a public secondary to the global list breaks route-domain affinity:
  the public NXDOMAIN wins over node-cache's answer.

Prove reachability live on a real host before proposing either shape: an ssh
probe, or a `/run/systemd/resolved.conf.d` drop-in test that you remove
afterwards.

## Pitfalls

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
nix fmt -- --check                  # or scoped: nix fmt <path>
grep -nE '^ *#' <file>.nix          # each survivor clears the comment bar
grep -rn "<new-option>" .           # one non-default consumer, or drop it
git diff --cached --name-only       # only the files you intended
```
