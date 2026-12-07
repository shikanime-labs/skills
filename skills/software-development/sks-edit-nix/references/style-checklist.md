# Style Checklist Detail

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
     nixtarPeer = nixtar // { url = "https://nixtar.taila659a.ts.net:9900"; };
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
   `sks-edit-text` references/comment-policy.md — facts unreachable from
   the repository; the rest are deleted.
